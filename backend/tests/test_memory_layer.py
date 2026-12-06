from datetime import datetime

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from memory.facts import FactCandidate
from memory.layer import (
    AboutMemoryWrite,
    FactMemoryWrite,
    SignalMemoryWrite,
    get_memory_layer,
)
from models import Base

ACCOUNT = "account-1"


@pytest.fixture
async def session():
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, expire_on_commit=False)
    async with factory() as db_session:
        yield db_session
    await engine.dispose()


async def test_write_signal_and_provide_learned(session) -> None:
    layer = get_memory_layer()
    result = await layer.write_memory(
        session,
        ACCOUNT,
        SignalMemoryWrite(kind="topic", text="quiet mornings"),
        source_type="user_edit",
        source_id="soul-1",
    )
    assert result.memory_type == "signal"
    assert result.memory_id

    bundle = await layer.provide_memories(session, ACCOUNT)
    assert [item.text for item in bundle.learned] == ["quiet mornings"]


async def test_write_fact_and_provide_history(session) -> None:
    layer = get_memory_layer()
    first = FactCandidate(
        subject_type="learner",
        subject_key="learner",
        predicate="residence",
        value="Shanghai",
        effective_time=datetime(2025, 1, 1),
        time_precision="month",
        evidence="I live in Shanghai.",
    )
    await layer.write_memory(
        session,
        ACCOUNT,
        FactMemoryWrite(candidate=first),
        source_type="conversation_message",
        source_id="message-1",
        user_text="I live in Shanghai.",
        now=datetime(2025, 1, 15),
    )
    second = FactCandidate(
        subject_type="learner",
        subject_key="learner",
        predicate="residence",
        value="Shenzhen",
        effective_time=datetime(2026, 11, 1),
        time_precision="month",
        evidence="I moved to Shenzhen last month.",
    )
    await layer.write_memory(
        session,
        ACCOUNT,
        FactMemoryWrite(candidate=second),
        source_type="conversation_message",
        source_id="message-2",
        user_text="I moved to Shenzhen last month.",
        now=datetime(2026, 11, 5),
    )
    await session.commit()

    bundle = await layer.provide_memories(
        session,
        ACCOUNT,
        query="Where did I live before?",
        now=datetime(2026, 12, 5),
    )
    assert [item.value for item in bundle.current_facts] == ["Shenzhen"]
    assert [item.value for item in bundle.history] == ["Shanghai"]


async def test_write_about_and_provide(session) -> None:
    layer = get_memory_layer()
    written = await layer.write_memory(
        session,
        ACCOUNT,
        AboutMemoryWrite(kind="interest", text="gardening"),
        source_type="onboarding",
        source_id="onboarding",
    )
    assert written.memory_type == "about"
    assert written.memory_id

    bundle = await layer.provide_memories(session, ACCOUNT)
    assert [(item.kind, item.text) for item in bundle.about] == [("interest", "gardening")]

    await session.commit()
    updated = await layer.write_memory(
        session,
        ACCOUNT,
        AboutMemoryWrite(
            action="update",
            item_id=written.memory_id,
            kind="preference",
            text="quiet mornings",
        ),
        source_type="user_edit",
        source_id="user_edit",
    )
    assert updated.outcome == "update"


async def test_use_memory_false_hides_about_and_facts(session) -> None:
    layer = get_memory_layer()
    await layer.write_memory(
        session,
        ACCOUNT,
        AboutMemoryWrite(kind="identity", text="learner"),
        source_type="user_edit",
        source_id="user_edit",
    )
    bundle = await layer.provide_memories(session, ACCOUNT, use_memory=False)
    assert bundle.about == []
    assert bundle.current_facts == []
