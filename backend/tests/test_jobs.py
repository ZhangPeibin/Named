from datetime import timedelta

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from clock import utcnow
from jobs.queue import enqueue_job, process_due_jobs
from models import AgentJob, Base


@pytest.fixture
async def session_factory():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    yield factory
    await engine.dispose()


async def test_enqueue_is_idempotent(session_factory) -> None:
    async with session_factory() as session:
        first = await enqueue_job(
            session,
            "test.job",
            payload={"value": 1},
            idempotency_key="same-key",
        )
        second = await enqueue_job(
            session,
            "test.job",
            payload={"value": 2},
            idempotency_key="same-key",
        )
        await session.commit()

        rows = list(await session.scalars(select(AgentJob)))
        assert len(rows) == 1
        assert first.id == second.id
        assert rows[0].payload_json == {"value": 1}


async def test_process_due_job_succeeds(session_factory) -> None:
    seen: list[str] = []

    async def handler(job: AgentJob) -> None:
        seen.append(job.type)

    async with session_factory() as session:
        await enqueue_job(
            session,
            "test.job",
            payload={},
            idempotency_key="success-key",
        )
        await session.commit()
        assert await process_due_jobs(session, {"test.job": handler}) == 1

        job = await session.scalar(select(AgentJob))
        assert job is not None
        assert job.status == "done"
        assert job.attempts == 1
        assert seen == ["test.job"]


async def test_process_failure_retries_then_fails(session_factory) -> None:
    async def failing(job: AgentJob) -> None:
        raise RuntimeError("boom")

    async with session_factory() as session:
        await enqueue_job(
            session,
            "test.job",
            payload={},
            idempotency_key="fail-key",
        )
        await session.commit()
        now = utcnow()
        assert await process_due_jobs(session, {"test.job": failing}, now=now) == 1

        job = await session.scalar(select(AgentJob))
        assert job is not None
        assert job.status == "pending"
        assert job.attempts == 1
        assert job.last_error_code == "RuntimeError"

        for _ in range(10):
            now = job.available_at + timedelta(seconds=1)
            await process_due_jobs(session, {"test.job": failing}, now=now)
            job = await session.scalar(select(AgentJob))
            assert job is not None
            if job.status == "failed":
                break

        assert job.status == "failed"
