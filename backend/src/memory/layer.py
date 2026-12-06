"""Application-facing memory API.

Callers use `write_memory` to record facts, signals, or about items and
`provide_memories` to read the sections used for prompt assembly.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from functools import lru_cache
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from clock import utcnow
from errors import ApiError
from memory.facts import (
    FactCandidate,
    delete_about_item,
    format_current_fact,
    format_history_fact,
    get_current_facts,
    get_relevant_history,
    resolve_about_item,
    resolve_fact,
    update_about_item,
)
from memory.service import (
    BOUNDARY_KINDS,
    MAX_CANDIDATE_ROWS,
    MAX_MEMORY_RESULTS,
    MemoryCandidate,
    bump_context_version,
    rank_memories,
    record_memories,
)
from models import MemoryItem

ABOUT_HEADER = "About the learner:"
CURRENT_FACTS_HEADER = "Current facts:"
HISTORY_HEADER = "Relevant history:"
LEARNED_HEADER = "Learned patterns and memories:"


class SignalMemoryWrite(BaseModel):
    memory_type: Literal["signal"] = "signal"
    kind: str = Field(min_length=1, max_length=32)
    text: str = Field(min_length=1, max_length=500)
    confidence: float = Field(default=0.8, ge=0, le=1)
    importance: float = Field(default=0.5, ge=0, le=1)
    relation: Literal["new", "replaces", "contradicts"] = "new"
    replaces_text: str | None = Field(default=None, max_length=500)


class FactMemoryWrite(BaseModel):
    memory_type: Literal["fact"] = "fact"
    candidate: FactCandidate


class AboutMemoryWrite(BaseModel):
    memory_type: Literal["about"] = "about"
    action: Literal["upsert", "update", "delete"] = "upsert"
    item_id: str | None = Field(default=None, max_length=36)
    kind: str | None = Field(default=None, min_length=1, max_length=32)
    text: str | None = Field(default=None, min_length=1, max_length=500)


MemoryWrite = SignalMemoryWrite | FactMemoryWrite | AboutMemoryWrite


class MemoryWriteResult(BaseModel):
    memory_type: str
    outcome: str
    memory_id: str | None = None
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class MemoryBundle:
    about: list[MemoryItem]
    current_facts: list[MemoryItem]
    history: list[MemoryItem]
    learned: list[MemoryItem]

    def sections(self) -> list[tuple[str, list[str]]]:
        sections: list[tuple[str, list[str]]] = []
        if self.about:
            sections.append(
                (
                    ABOUT_HEADER,
                    [f"- {item.kind}: {item.text} (source: {item.source})" for item in self.about],
                )
            )
        if self.current_facts:
            sections.append(
                (
                    CURRENT_FACTS_HEADER,
                    [format_current_fact(item) for item in self.current_facts],
                )
            )
        if self.history:
            sections.append(
                (
                    HISTORY_HEADER,
                    [format_history_fact(item) for item in self.history],
                )
            )
        if self.learned:
            sections.append(
                (
                    LEARNED_HEADER,
                    [f"- {item.kind}: {item.text}" for item in self.learned],
                )
            )
        return sections


class MemoryLayer:
    async def write_memory(
        self,
        session: AsyncSession,
        account_id: str,
        memory: MemoryWrite,
        *,
        source_type: str,
        source_id: str,
        user_text: str | None = None,
        now: datetime | None = None,
    ) -> MemoryWriteResult:
        if isinstance(memory, FactMemoryWrite):
            if user_text is None:
                raise ValueError("Fact writes require user_text for evidence validation.")
            result = await resolve_fact(
                session,
                account_id,
                memory.candidate,
                user_text=user_text,
                source_type=source_type,
                source_id=source_id,
                now=now,
            )
            await bump_context_version(session, account_id)
            return MemoryWriteResult(
                memory_type="fact",
                outcome=result.outcome,
                memory_id=result.row.id if result.row is not None else None,
                reason=result.reason,
            )

        if isinstance(memory, AboutMemoryWrite):
            item = await self._write_about(
                session,
                account_id,
                memory,
                source_type=source_type,
                source_id=source_id,
                now=now,
            )
            await bump_context_version(session, account_id)
            return MemoryWriteResult(
                memory_type="about",
                outcome=memory.action,
                memory_id=item.id if item is not None else None,
            )

        candidate = MemoryCandidate(
            kind=memory.kind,
            text=memory.text,
            confidence=memory.confidence,
            importance=memory.importance,
            relation=memory.relation,
            replaces_text=memory.replaces_text,
        )
        rows = await record_memories(
            session,
            account_id,
            [candidate],
            source_type=source_type,
            source_id=source_id,
            now=now,
        )
        row = rows[0] if rows else None
        return MemoryWriteResult(
            memory_type="signal",
            outcome="recorded" if row is not None else "skipped",
            memory_id=row.id if row is not None else None,
        )

    async def _write_about(
        self,
        session: AsyncSession,
        account_id: str,
        memory: AboutMemoryWrite,
        *,
        source_type: str,
        source_id: str,
        now: datetime | None,
    ) -> MemoryItem | None:
        if memory.action == "upsert":
            if memory.kind is None or memory.text is None:
                raise ValueError("About upsert requires kind and text.")
            return await resolve_about_item(
                session,
                account_id,
                kind=memory.kind,
                text=memory.text,
                source_type=source_type,
                source_id=source_id,
                now=now,
            )

        if memory.item_id is None:
            raise ValueError("About update/delete requires item_id.")
        item = await session.scalar(
            select(MemoryItem).where(
                MemoryItem.id == memory.item_id,
                MemoryItem.account_id == account_id,
                MemoryItem.scope == "about",
                MemoryItem.deleted_at.is_(None),
            )
        )
        if item is None:
            raise ApiError(
                "Soul item not found.",
                status_code=404,
                code="soul_item_not_found",
            )
        if memory.action == "delete":
            await delete_about_item(session, item, now=now)
            return item
        return await update_about_item(
            session,
            item,
            kind=memory.kind or item.kind,
            text=memory.text or item.text,
            now=now,
        )

    async def provide_memories(
        self,
        session: AsyncSession,
        account_id: str,
        *,
        focus_context: str = "",
        user_text: str = "",
        query: str | None = None,
        use_memory: bool = True,
        now: datetime | None = None,
    ) -> MemoryBundle:
        current_time = now or utcnow()
        query_text = query if query is not None else f"{focus_context} {user_text}"

        about: list[MemoryItem] = []
        if use_memory:
            about = list(
                await session.scalars(
                    select(MemoryItem)
                    .where(
                        MemoryItem.account_id == account_id,
                        MemoryItem.scope == "about",
                        MemoryItem.status == "active",
                        MemoryItem.deleted_at.is_(None),
                    )
                    .order_by(MemoryItem.created_at)
                )
            )

        current_facts = (
            await get_current_facts(session, account_id, now=current_time) if use_memory else []
        )
        history = (
            await get_relevant_history(
                session,
                account_id,
                query=query_text,
                now=current_time,
            )
            if use_memory
            else []
        )

        learned_rows = list(
            await session.scalars(
                select(MemoryItem)
                .where(
                    MemoryItem.account_id == account_id,
                    MemoryItem.deleted_at.is_(None),
                    MemoryItem.status == "active",
                    MemoryItem.scope == "learned",
                    MemoryItem.kind.not_in(BOUNDARY_KINDS),
                    (MemoryItem.expires_at.is_(None)) | (MemoryItem.expires_at > current_time),
                )
                .order_by(MemoryItem.last_seen_at.desc())
                .limit(MAX_CANDIDATE_ROWS)
            )
        )
        learned = rank_memories(
            learned_rows,
            focus_context=focus_context or query_text,
            user_text=user_text or query_text,
            now=current_time,
        )[:MAX_MEMORY_RESULTS]

        return MemoryBundle(
            about=about,
            current_facts=current_facts,
            history=history,
            learned=learned,
        )


@lru_cache
def get_memory_layer() -> MemoryLayer:
    return MemoryLayer()
