from __future__ import annotations

import asyncio
import hashlib
import time
from collections import OrderedDict
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agents.metrics import counter
from clock import utcnow
from models import AgentCache

L1_MAX_ENTRIES = 256


def prompt_hash(system_prompt: str) -> str:
    return hashlib.sha256(system_prompt.encode()).hexdigest()[:32]


def make_cache_key(
    *,
    agent: str,
    prompt: str,
    model: str,
    normalized_input: str,
) -> str:
    payload = f"{agent}|{prompt}|{model}|{normalized_input}"
    return hashlib.sha256(payload.encode()).hexdigest()


def normalize_input(text: str) -> str:
    return " ".join(text.lower().split())


class ContentCache:
    def __init__(self) -> None:
        self._l1: OrderedDict[str, tuple[float, dict[str, Any]]] = OrderedDict()
        self._locks: dict[str, asyncio.Lock] = {}

    def clear(self) -> None:
        self._l1.clear()
        self._locks.clear()

    def _l1_get(self, key: str) -> dict[str, Any] | None:
        entry = self._l1.get(key)
        if entry is None:
            return None
        expires_at, payload = entry
        if expires_at <= time.monotonic():
            self._l1.pop(key, None)
            return None
        self._l1.move_to_end(key)
        return payload

    def _l1_put(self, key: str, payload: dict[str, Any], ttl_seconds: float) -> None:
        self._l1[key] = (time.monotonic() + ttl_seconds, payload)
        self._l1.move_to_end(key)
        while len(self._l1) > L1_MAX_ENTRIES:
            self._l1.popitem(last=False)

    async def get(
        self,
        session: AsyncSession,
        key: str,
        *,
        now: datetime | None = None,
    ) -> dict[str, Any] | None:
        cached = self._l1_get(key)
        if cached is not None:
            counter("agent_cache_hits_total", {"tier": "l1"})
            return cached
        current_time = now or utcnow()
        row = await session.scalar(select(AgentCache).where(AgentCache.cache_key == key))
        if row is None or row.expires_at <= current_time:
            counter("agent_cache_misses_total")
            return None
        counter("agent_cache_hits_total", {"tier": "l2"})
        ttl = (row.expires_at - current_time).total_seconds()
        self._l1_put(key, row.payload_json, ttl)
        return row.payload_json

    async def put(
        self,
        session: AsyncSession,
        key: str,
        *,
        agent: str,
        prompt: str,
        model: str,
        payload: dict[str, Any],
        ttl_seconds: float,
        now: datetime | None = None,
    ) -> None:
        current_time = now or utcnow()
        expires_at = current_time + timedelta(seconds=ttl_seconds)
        row = await session.scalar(select(AgentCache).where(AgentCache.cache_key == key))
        if row is None:
            session.add(
                AgentCache(
                    cache_key=key,
                    agent=agent,
                    prompt_hash=prompt,
                    model=model,
                    payload_json=payload,
                    expires_at=expires_at,
                )
            )
        else:
            row.agent = agent
            row.prompt_hash = prompt
            row.model = model
            row.payload_json = payload
            row.expires_at = expires_at
        await session.flush()
        self._l1_put(key, payload, ttl_seconds)

    async def get_or_create(
        self,
        session: AsyncSession,
        key: str,
        factory: Callable[[], Awaitable[dict[str, Any]]],
        *,
        agent: str,
        prompt: str,
        model: str,
        ttl_seconds: float,
        now: datetime | None = None,
    ) -> dict[str, Any]:
        cached = await self.get(session, key, now=now)
        if cached is not None:
            return cached
        lock = self._locks.setdefault(key, asyncio.Lock())
        async with lock:
            cached = await self.get(session, key, now=now)
            if cached is not None:
                return cached
            payload = await factory()
            await self.put(
                session,
                key,
                agent=agent,
                prompt=prompt,
                model=model,
                payload=payload,
                ttl_seconds=ttl_seconds,
                now=now,
            )
            return payload


content_cache = ContentCache()
