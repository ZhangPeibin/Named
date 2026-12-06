from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from clock import utcnow
from config import get_settings
from database import SessionFactory
from memory.agent import FactExtractor, get_fact_extractor
from memory.facts import FactRejected
from memory.layer import FactMemoryWrite, MemoryWriteResult, get_memory_layer
from models import SoulProfile

logger = logging.getLogger("named.memory")


async def extract_and_record_turn(
    account_id: str,
    user_text: str,
    source_id: str,
    *,
    source_type: str = "conversation_message",
    now: datetime | None = None,
    session_factory: async_sessionmaker[AsyncSession] = SessionFactory,
    extractor: FactExtractor | None = None,
) -> list[MemoryWriteResult]:
    settings = get_settings()
    if not settings.memory_timeline_enabled:
        return []

    try:
        fact_extractor = extractor or get_fact_extractor()
    except Exception:
        logger.warning("Memory extraction skipped: AI provider unavailable")
        return []

    async with session_factory() as session:
        profile = await session.get(SoulProfile, account_id)
        native_language = profile.native_language if profile is not None else "unknown"
        try:
            output = await fact_extractor.extract(
                user_text=user_text,
                native_language=native_language,
                today=(now or utcnow()).date(),
            )
        except Exception as exc:
            logger.warning("Memory extraction failed error=%s", type(exc).__name__)
            return []

        results: list[MemoryWriteResult] = []
        layer = get_memory_layer()
        for candidate in output.facts:
            try:
                result = await layer.write_memory(
                    session,
                    account_id,
                    FactMemoryWrite(candidate=candidate),
                    source_type=source_type,
                    source_id=source_id,
                    user_text=user_text,
                    now=now,
                )
            except FactRejected as exc:
                logger.info("Memory candidate rejected reason=%s", exc.reason)
                continue
            except Exception as exc:
                logger.warning("Memory candidate failed error=%s", type(exc).__name__)
                continue
            results.append(result)
            logger.info(
                "Memory resolved subject=%s predicate=%s outcome=%s reason=%s",
                candidate.subject_key,
                candidate.predicate,
                result.outcome,
                result.reason,
            )

        await session.commit()
        return results


async def record_facts(
    session: AsyncSession,
    account_id: str,
    facts: list[dict[str, Any]],
    *,
    user_text: str,
    source_type: str,
    source_id: str,
    now: datetime | None = None,
) -> list[MemoryWriteResult]:
    """Record already-extracted facts. Useful for tests and non-Talk surfaces."""
    from memory.facts import FactCandidate

    layer = get_memory_layer()
    results: list[MemoryWriteResult] = []
    for raw in facts:
        candidate = FactCandidate.model_validate(raw)
        results.append(
            await layer.write_memory(
                session,
                account_id,
                FactMemoryWrite(candidate=candidate),
                source_type=source_type,
                source_id=source_id,
                user_text=user_text,
                now=now,
            )
        )
    await session.flush()
    return results
