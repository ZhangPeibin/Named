import asyncio
from datetime import timedelta

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from agents.cache import ContentCache, make_cache_key, normalize_input
from clock import utcnow
from models import Base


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


@pytest.fixture
def cache() -> ContentCache:
    instance = ContentCache()
    yield instance
    instance.clear()


async def test_cache_hit_and_ttl(session_factory, cache) -> None:
    key = make_cache_key(
        agent="test",
        prompt="v1",
        model="m",
        normalized_input=normalize_input("Hello"),
    )
    now = utcnow()
    async with session_factory() as session:
        await cache.put(
            session,
            key,
            agent="test",
            prompt="v1",
            model="m",
            payload={"value": 1},
            ttl_seconds=60,
            now=now,
        )
        await session.commit()

    async with session_factory() as session:
        assert await cache.get(session, key, now=now) == {"value": 1}
        cache.clear()
        assert await cache.get(session, key, now=now + timedelta(seconds=61)) is None


async def test_get_or_create_is_single_flight(session_factory, cache) -> None:
    key = make_cache_key(
        agent="test",
        prompt="v1",
        model="m",
        normalized_input="slow",
    )
    calls = 0

    async def factory() -> dict[str, int]:
        nonlocal calls
        calls += 1
        await asyncio.sleep(0.05)
        return {"value": calls}

    async def one() -> dict:
        async with session_factory() as session:
            return await cache.get_or_create(
                session,
                key,
                factory,
                agent="test",
                prompt="v1",
                model="m",
                ttl_seconds=60,
            )

    first, second = await asyncio.gather(one(), one())
    assert calls == 1
    assert first == second == {"value": 1}
