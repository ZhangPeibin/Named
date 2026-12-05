from __future__ import annotations

import logging
import os
import socket
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from agents.metrics import counter, observe
from clock import utcnow
from models import AgentJob

logger = logging.getLogger("named.jobs")

MAX_ATTEMPTS = 5
STUCK_AFTER_SECONDS = 300


def worker_id() -> str:
    return f"{socket.gethostname()}:{os.getpid()}"


async def enqueue_job(
    session: AsyncSession,
    job_type: str,
    *,
    payload: dict[str, Any],
    idempotency_key: str,
    account_id: str | None = None,
    available_at: datetime | None = None,
) -> AgentJob:
    existing = await session.scalar(
        select(AgentJob).where(AgentJob.idempotency_key == idempotency_key)
    )
    if existing is not None:
        return existing

    job = AgentJob(
        type=job_type,
        account_id=account_id,
        payload_json=payload,
        status="pending",
        attempts=0,
        available_at=available_at or utcnow(),
        idempotency_key=idempotency_key,
    )
    try:
        async with session.begin_nested():
            session.add(job)
            await session.flush()
    except IntegrityError:
        existing = await session.scalar(
            select(AgentJob).where(AgentJob.idempotency_key == idempotency_key)
        )
        if existing is not None:
            return existing
        raise
    return job


async def _recover_stuck_jobs(session: AsyncSession, now: datetime) -> None:
    cutoff = now - timedelta(seconds=STUCK_AFTER_SECONDS)
    await session.execute(
        update(AgentJob)
        .where(
            AgentJob.status == "running",
            AgentJob.locked_at.is_not(None),
            AgentJob.locked_at < cutoff,
        )
        .values(status="pending", locked_at=None, locked_by=None, updated_at=now)
    )


async def process_due_jobs(
    session: AsyncSession,
    handlers: dict[str, Callable[[AgentJob], Awaitable[None]]],
    *,
    now: datetime | None = None,
    limit: int = 10,
) -> int:
    current_time = now or utcnow()
    await _recover_stuck_jobs(session, current_time)
    await session.commit()

    statement = (
        select(AgentJob)
        .where(
            AgentJob.status == "pending",
            AgentJob.available_at <= current_time,
        )
        .order_by(AgentJob.available_at)
        .limit(limit)
    )
    if session.get_bind().dialect.name != "sqlite":
        statement = statement.with_for_update(skip_locked=True)
    jobs = list(await session.scalars(statement))
    if not jobs:
        return 0

    owner = worker_id()
    for job in jobs:
        observe(
            "agent_job_lag_ms",
            max(0.0, (current_time - job.available_at).total_seconds() * 1000),
            {"type": job.type},
        )
        job.status = "running"
        job.locked_at = current_time
        job.locked_by = owner
        job.attempts += 1
    await session.commit()

    processed = 0
    for job in jobs:
        handler = handlers.get(job.type)
        try:
            if handler is None:
                raise ValueError(f"Unknown job type: {job.type}")
            await handler(job)
        except Exception as exc:
            logger.warning(
                "Job failed type=%s id=%s attempt=%d error=%s",
                job.type,
                job.id,
                job.attempts,
                type(exc).__name__,
            )
            job.last_error_code = type(exc).__name__[:64]
            if job.attempts >= MAX_ATTEMPTS:
                job.status = "failed"
            else:
                job.status = "pending"
                job.available_at = current_time + timedelta(seconds=min(60, 5 * job.attempts))
        else:
            job.status = "done"
            job.last_error_code = None
        finally:
            counter(
                "agent_jobs_processed_total",
                {"type": job.type, "outcome": job.status},
            )
            job.locked_at = None
            job.locked_by = None
            job.updated_at = current_time
            await session.commit()
        processed += 1
    return processed
