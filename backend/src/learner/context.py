from __future__ import annotations

import re
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from agents.cache import content_cache, make_cache_key, normalize_input
from clock import utcnow
from config import Settings
from experience.context import get_experience_context
from memory.layer import (
    ABOUT_HEADER,
    CURRENT_FACTS_HEADER,
    HISTORY_HEADER,
    LEARNED_HEADER,
    format_current_fact,
    format_history_fact,
    get_memory_layer,
)
from memory.service import get_boundary_terms, get_word_memory_context
from models import SoulProfile
from talk.errors import get_error_profile_context

MAX_LEARNER_CONTEXT_CHARS = 1800

_WORDS_HEADER = "Word encounters:"
_ERRORS_HEADER = "Recurring errors:"
_EXPERIENCES_HEADER = "Relevant experiences:"

_LEADING_BULLET = re.compile(r"^-\s*")
_SOURCE_SUFFIX = re.compile(r"\s*\(source: [^)]*\)\s*$")
_TRAILING_DETAIL = re.compile(r"\s*\([^)]*\)\s*$")
_KIND_PREFIX = re.compile(r"^[a-z_]+:\s*")


def _line_key(line: str) -> str:
    text = _LEADING_BULLET.sub("", line.strip())
    text = _SOURCE_SUFFIX.sub("", text)
    text = _TRAILING_DETAIL.sub("", text)
    text = _KIND_PREFIX.sub("", text)
    return " ".join(text.lower().split())


def _split_lines(block: str) -> list[str]:
    return [line.strip() for line in block.splitlines() if line.strip()]


def _apply_boundaries(lines: list[str], boundaries: list[str]) -> list[str]:
    if not boundaries:
        return lines
    return [
        line
        for line in lines
        if not any(term in " ".join(line.lower().split()) for term in boundaries)
    ]


def _dedupe_lines(lines: list[str], seen: set[str]) -> list[str]:
    deduped: list[str] = []
    for line in lines:
        key = _line_key(line)
        if not key or key in seen:
            continue
        seen.add(key)
        deduped.append(line)
    return deduped


def _fit_lines(lines: list[str], budget: int) -> list[str]:
    fitted: list[str] = []
    used = 0
    for line in lines:
        cost = len(line) + 1
        if used + cost <= budget:
            fitted.append(line)
            used += cost
            continue
        remaining = budget - used - 1
        if remaining > 0:
            fitted.append(line[:remaining])
        break
    return fitted


def _render_sections(sections: list[tuple[str, list[str]]], budget: int) -> str:
    rendered: list[str] = []
    used = 0
    for header, lines in sections:
        if not lines:
            continue
        header_cost = len(header) + 1
        if used + header_cost > budget:
            break
        body = _fit_lines(lines, budget - used - header_cost)
        if not body:
            continue
        rendered.append(header)
        rendered.extend(body)
        used += header_cost + sum(len(line) + 1 for line in body)
    return "\n".join(rendered)


async def _profile_lines(session: AsyncSession, account_id: str) -> list[str]:
    profile = await session.get(SoulProfile, account_id)
    if profile is None:
        return []
    lines = [f"- profile: native language {profile.native_language}"]
    if profile.age is not None:
        lines.append(f"- profile: age {profile.age} (learner-provided; do not infer)")
    if profile.gender is not None:
        lines.append(f"- profile: gender {profile.gender} (learner-provided; do not infer)")
    return lines


async def build_learner_context(
    session: AsyncSession,
    account_id: str,
    *,
    focus_context: str,
    user_text: str,
    settings: Settings,
    use_memory: bool = True,
    now: datetime | None = None,
) -> str:
    current_time = now or utcnow()
    profile = await session.get(SoulProfile, account_id)
    context_version = profile.context_version if profile is not None else 0
    cache_key = make_cache_key(
        agent="learner_context",
        prompt="v1",
        model="none",
        normalized_input=normalize_input(
            f"{account_id}|{context_version}|{int(use_memory)}|{focus_context}|{user_text}"
        ),
    )
    cached = await content_cache.get(session, cache_key, now=current_time)
    if cached is not None:
        return str(cached.get("text", ""))

    seen: set[str] = set()
    sections: list[tuple[str, list[str]]] = []
    boundaries = await get_boundary_terms(session, account_id)

    bundle = await get_memory_layer().provide_memories(
        session,
        account_id,
        focus_context=focus_context,
        user_text=user_text,
        use_memory=use_memory,
        now=current_time,
    )

    about = await _profile_lines(session, account_id)
    about.extend(f"- {item.kind}: {item.text} (source: {item.source})" for item in bundle.about)
    about = _apply_boundaries(about, boundaries)
    sections.append((ABOUT_HEADER, _dedupe_lines(about, seen)))

    current_facts = [format_current_fact(row) for row in bundle.current_facts]
    current_facts = _apply_boundaries(current_facts, boundaries)
    sections.append((CURRENT_FACTS_HEADER, _dedupe_lines(current_facts, seen)))

    history = [format_history_fact(row) for row in bundle.history]
    history = _apply_boundaries(history, boundaries)
    sections.append((HISTORY_HEADER, _dedupe_lines(history, seen)))

    words = _split_lines(await get_word_memory_context(session, account_id, now=current_time))
    words = _apply_boundaries(words, boundaries)
    sections.append((_WORDS_HEADER, _dedupe_lines(words, seen)))

    learned = [f"- {item.kind}: {item.text}" for item in bundle.learned]
    learned = _apply_boundaries(learned, boundaries)
    sections.append((LEARNED_HEADER, _dedupe_lines(learned, seen)))

    errors = _split_lines(await get_error_profile_context(session, account_id, now=current_time))
    errors = _apply_boundaries(errors, boundaries)
    sections.append((_ERRORS_HEADER, _dedupe_lines(errors, seen)))

    try:
        experiences = _split_lines(
            await get_experience_context(
                session,
                account_id,
                focus_context=focus_context,
                user_text=user_text,
                settings=settings,
                now=current_time,
            )
        )
    except Exception:
        experiences = []
    experiences = _apply_boundaries(experiences, boundaries)
    sections.append((_EXPERIENCES_HEADER, _dedupe_lines(experiences, seen)))

    text = _render_sections(sections, MAX_LEARNER_CONTEXT_CHARS)
    await content_cache.put(
        session,
        cache_key,
        agent="learner_context",
        prompt="v1",
        model="none",
        payload={"text": text},
        ttl_seconds=60,
        now=current_time,
    )
    return text
