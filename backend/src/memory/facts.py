from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from clock import utcnow
from models import EntityAlias, MemoryItem

SubjectType = Literal[
    "learner",
    "companion",
    "relation",
    "named_person",
    "group",
    "unknown",
]
TimePrecision = Literal["day", "month", "year", "unknown"]
FactIntent = Literal["assert", "retract", "historical"]
ReplyMode = Literal["acknowledge", "confirm_update", "clarify", "recall_history"]


class FactRejected(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class FactCandidate(BaseModel):
    subject_type: SubjectType = "unknown"
    subject_key: str | None = Field(default=None, max_length=64)
    subject_label: str | None = Field(default=None, max_length=120)
    subject_mention: str | None = Field(default=None, max_length=120)
    predicate: str = Field(min_length=1, max_length=32)
    value: str = Field(default="", max_length=200)
    effective_time: datetime | None = None
    time_precision: TimePrecision = "unknown"
    evidence: str = Field(min_length=1, max_length=1000)
    hedged: bool = False
    intent: FactIntent = "assert"
    confidence: float = Field(default=0.8, ge=0, le=1)
    importance: float = Field(default=0.6, ge=0, le=1)


@dataclass(frozen=True, slots=True)
class NormalizedSubject:
    type: str
    key: str
    label: str


@dataclass(frozen=True, slots=True)
class FactResolution:
    row: MemoryItem | None
    outcome: str
    reason: str


RELATION_ALIASES = {
    "mom": "mother",
    "mum": "mother",
    "mother": "mother",
    "妈妈": "mother",
    "妈": "mother",
    "dad": "father",
    "father": "father",
    "爸爸": "father",
    "爸": "father",
    "sis": "sister",
    "sister": "sister",
    "姐姐": "sister",
    "妹妹": "sister",
    "brother": "brother",
    "哥哥": "brother",
    "弟弟": "brother",
    "friend": "friend",
    "朋友": "friend",
    "wife": "partner",
    "husband": "partner",
    "partner": "partner",
    "girlfriend": "partner",
    "boyfriend": "partner",
    "boss": "boss",
    "manager": "boss",
}

MULTI_RELATIONS = frozenset({"sister", "brother", "friend", "cousin", "aunt", "uncle"})

AI_SOURCE_TYPES = frozenset({"ai_inference", "agent_inference"})
USER_SOURCE_TYPES = frozenset({"conversation_message", "user_message", "user_edit", "onboarding"})

EXPLICIT_UPDATE_MARKERS = (
    "moved",
    "move to",
    "relocated",
    "changed",
    "now live",
    "now lives",
    "now living",
    "now in",
    "since",
    "starting",
    "from now on",
    "again",
    "back to",
    "搬到",
    "搬去",
    "搬回",
    "现在住",
    "现在在",
    "改成",
    "换到",
    "换了",
    "后来",
    "又住",
)

TEMPORAL_CUES = (
    "before",
    "previously",
    "used to",
    "in the past",
    "last year",
    "last month",
    "years ago",
    "ago",
    "remember",
    "formerly",
    "以前",
    "原来",
    "之前",
    "去年",
    "上个月",
    "还记得",
    "过去",
    "曾经",
    "记得",
)

PREDICATE_KEYWORDS = {
    "residence": (
        "live",
        "lives",
        "living",
        "home",
        "reside",
        "residence",
        "住",
        "居住",
        "家在",
    ),
    "job": ("work", "works", "working", "job", "career", "工作", "职业", "上班"),
    "school": ("school", "study", "studies", "university", "college", "学校", "上学", "大学"),
    "relationship": (
        "married",
        "single",
        "divorced",
        "relationship",
        "boyfriend",
        "girlfriend",
        "结婚",
        "单身",
        "离婚",
        "对象",
    ),
}

SPACE_RE = re.compile(r"\s+")


def _normalized(text: str) -> str:
    return SPACE_RE.sub(" ", text.strip().lower())


def _hash_key(*parts: str) -> str:
    return hashlib.sha256("|".join(parts).encode()).hexdigest()


def _source_authority(source_type: str) -> float:
    if source_type in USER_SOURCE_TYPES:
        return 1.0
    if source_type in AI_SOURCE_TYPES:
        return 0.4
    return 0.4


def _kind_for_predicate(predicate: str) -> str:
    if predicate in {"residence", "job", "school", "relationship", "name"}:
        return "identity"
    return "identity"


def _scope_for(subject_key: str, predicate: str, source_type: str) -> str:
    if subject_key == "learner" and predicate != "name" and source_type in USER_SOURCE_TYPES:
        return "about"
    return "learned"


def _values_equal(left: str | None, right: str | None) -> bool:
    if left is None or right is None:
        return False
    return _normalized(left) == _normalized(right)


def _parse_time(value: datetime | date | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value
    return datetime.combine(value, datetime.min.time())


def _covers(row: MemoryItem, at: datetime) -> bool:
    if row.valid_from is not None and row.valid_from > at:
        return False
    return row.valid_until is None or row.valid_until > at


def _relation_from_label(label: str | None, key: str | None) -> str | None:
    raw = (key or "").strip().lower()
    if raw.startswith("relation:"):
        parts = raw.split(":")
        raw = parts[1] if len(parts) > 1 else ""
    if not raw and label:
        raw = _normalized(label)
        raw = re.sub(r"^(my|the)\s+", "", raw)
        raw = raw.split(":")[0].strip()
    canonical = RELATION_ALIASES.get(raw, raw)
    return canonical or None


def _named_person_from_label(label: str | None, key: str | None, mention: str | None) -> str | None:
    raw = (key or "").strip()
    if raw.lower().startswith("person:"):
        raw = raw.split(":", 1)[1]
    if not raw:
        raw = (mention or label or "").strip()
        raw = _normalized(re.sub(r"^(my|the)\s+", "", raw))
    raw = _normalized(raw)
    raw = re.sub(r"[^a-z0-9\u4e00-\u9fff' -]", "", raw).strip()
    return raw or None


async def normalize_subject(
    session: AsyncSession,
    account_id: str,
    candidate: FactCandidate,
) -> NormalizedSubject:
    subject_type = candidate.subject_type
    label = (
        candidate.subject_label or candidate.subject_mention or candidate.subject_key or ""
    ).strip()
    key = (candidate.subject_key or "").strip()

    if subject_type == "learner":
        return NormalizedSubject("learner", "learner", label or "learner")
    if subject_type == "companion":
        return NormalizedSubject("companion", "companion", label or "companion")
    if subject_type == "relation":
        relation = _relation_from_label(label, key)
        if relation is None:
            raise FactRejected("unknown_relation")
        suffix = ""
        if key.lower().startswith("relation:"):
            parts = key.split(":")
            if len(parts) > 2 and parts[2].strip():
                suffix = ":" + _normalized(parts[2])
        if not suffix and relation in MULTI_RELATIONS:
            suffix = ":unspecified"
        return NormalizedSubject("relation", f"relation:{relation}{suffix}", label or relation)
    if subject_type == "named_person":
        person = _named_person_from_label(label, key, candidate.subject_mention)
        if person is None:
            raise FactRejected("unknown_person")
        alias = await _lookup_alias(session, account_id, person)
        if alias is not None:
            return NormalizedSubject("named_person", alias, label or person)
        return NormalizedSubject("named_person", f"person:{person}", label or person)
    if subject_type == "group":
        group = (
            _normalized(key.split(":", 1)[1])
            if key.lower().startswith("group:")
            else _normalized(label)
        )
        group = re.sub(r"^(my|the)\s+", "", group) or "other"
        return NormalizedSubject("group", f"group:{group}", label or group)
    raise FactRejected("unknown_subject")


async def _lookup_alias(session: AsyncSession, account_id: str, alias: str) -> str | None:
    row = await session.scalar(
        select(EntityAlias).where(
            EntityAlias.account_id == account_id,
            EntityAlias.alias == _normalized(alias),
        )
    )
    return row.subject_key if row is not None else None


def _validate_candidate(candidate: FactCandidate, user_text: str) -> None:
    evidence = _normalized(candidate.evidence)
    if not evidence or evidence not in _normalized(user_text):
        raise FactRejected("evidence_not_found")
    if candidate.subject_mention:
        mention = _normalized(candidate.subject_mention)
        if mention and mention not in _normalized(user_text):
            raise FactRejected("subject_mention_not_found")
    if candidate.intent != "retract" and not candidate.value.strip():
        raise FactRejected("missing_value")


def _explicit_update(text: str) -> bool:
    lowered = _normalized(text)
    return any(marker in lowered for marker in EXPLICIT_UPDATE_MARKERS)


def has_temporal_cue(text: str) -> bool:
    lowered = _normalized(text)
    return any(cue in lowered for cue in TEMPORAL_CUES)


def detect_predicates(text: str) -> set[str]:
    lowered = _normalized(text)
    return {
        predicate
        for predicate, keywords in PREDICATE_KEYWORDS.items()
        if any(keyword in lowered for keyword in keywords)
    }


async def _slot_rows(
    session: AsyncSession,
    account_id: str,
    subject_key: str,
    predicate: str,
) -> list[MemoryItem]:
    statement = (
        select(MemoryItem)
        .where(
            MemoryItem.account_id == account_id,
            MemoryItem.subject_key == subject_key,
            MemoryItem.predicate == predicate,
            MemoryItem.deleted_at.is_(None),
        )
        .order_by(MemoryItem.valid_from, MemoryItem.created_at)
    )
    if session.get_bind().dialect.name != "sqlite":
        statement = statement.with_for_update()
    return list(await session.scalars(statement))


async def _source_already_recorded(
    session: AsyncSession,
    account_id: str,
    source_type: str,
    source_id: str,
    subject_key: str,
    predicate: str,
) -> MemoryItem | None:
    if not source_id:
        return None
    return await session.scalar(
        select(MemoryItem).where(
            MemoryItem.account_id == account_id,
            MemoryItem.source_type == source_type,
            MemoryItem.source_id == source_id,
            MemoryItem.subject_key == subject_key,
            MemoryItem.predicate == predicate,
            MemoryItem.deleted_at.is_(None),
        )
    )


def _new_row(
    *,
    account_id: str,
    subject: NormalizedSubject,
    candidate: FactCandidate,
    effective: datetime,
    now: datetime,
    source_type: str,
    source_id: str,
    status: str,
    relation_confidence: float,
    valid_until: datetime | None = None,
) -> MemoryItem:
    label = subject.label or subject.key
    value = candidate.value.strip()
    text = f"{label} | {candidate.predicate}: {value}"[:500]
    return MemoryItem(
        account_id=account_id,
        scope=_scope_for(subject.key, candidate.predicate, source_type),
        kind=_kind_for_predicate(candidate.predicate),
        text=text,
        canonical_key=_hash_key(subject.key, candidate.predicate, value, effective.isoformat()),
        source_type=source_type,
        source_id=source_id,
        confidence=candidate.confidence,
        importance=candidate.importance,
        mention_count=1,
        first_seen_at=now,
        last_seen_at=now,
        status=status,
        subject_type=subject.type,
        subject_key=subject.key,
        subject_label=subject.label,
        predicate=candidate.predicate,
        value=value,
        time_precision=candidate.time_precision,
        recorded_at=now,
        evidence=candidate.evidence[:1000],
        source_authority=_source_authority(source_type),
        relation_confidence=relation_confidence,
        valid_from=effective,
        valid_until=valid_until,
    )


def _merge_existing(
    row: MemoryItem,
    candidate: FactCandidate,
    *,
    now: datetime,
    source_type: str,
    source_id: str,
) -> None:
    row.last_seen_at = now
    row.mention_count += 1
    row.confidence = max(row.confidence, candidate.confidence)
    row.importance = max(row.importance, candidate.importance)
    row.evidence = candidate.evidence[:1000]
    row.source_type = source_type
    row.source_id = source_id
    row.source_authority = max(row.source_authority, _source_authority(source_type))
    if row.status != "active":
        row.status = "active"
        row.valid_until = None
        row.superseded_at = None
        row.superseded_by = None


async def resolve_fact(
    session: AsyncSession,
    account_id: str,
    candidate: FactCandidate,
    *,
    user_text: str,
    source_type: str = "conversation_message",
    source_id: str = "",
    now: datetime | None = None,
) -> FactResolution:
    _validate_candidate(candidate, user_text)
    current_time = now or utcnow()
    subject = await normalize_subject(session, account_id, candidate)

    existing_source = await _source_already_recorded(
        session,
        account_id,
        source_type,
        source_id,
        subject.key,
        candidate.predicate,
    )
    if existing_source is not None:
        return FactResolution(existing_source, "duplicate", "source_already_recorded")

    effective = _parse_time(candidate.effective_time) or current_time
    rows = await _slot_rows(session, account_id, subject.key, candidate.predicate)
    current = [row for row in rows if row.status == "active" and _covers(row, effective)]

    if candidate.intent == "retract":
        for row in current:
            row.status = "superseded"
            row.valid_until = effective
            row.superseded_at = current_time
        await session.flush()
        return FactResolution(None, "retracted", "retract")

    if candidate.intent == "historical":
        same = next((row for row in rows if _values_equal(row.value, candidate.value)), None)
        if same is not None:
            _merge_existing(
                same,
                candidate,
                now=current_time,
                source_type=source_type,
                source_id=source_id,
            )
            if same.status == "active":
                same.status = "superseded"
                same.valid_until = current_time
                same.superseded_at = current_time
            await session.flush()
            return FactResolution(same, "merged", "historical_merge")
        row = _new_row(
            account_id=account_id,
            subject=subject,
            candidate=candidate,
            effective=effective,
            now=current_time,
            source_type=source_type,
            source_id=source_id,
            status="superseded",
            relation_confidence=0.9,
            valid_until=current_time,
        )
        session.add(row)
        await session.flush()
        return FactResolution(row, "created", "historical")

    same_active = next(
        (
            row
            for row in rows
            if row.status == "active" and _values_equal(row.value, candidate.value)
        ),
        None,
    )
    if same_active is not None:
        _merge_existing(
            same_active,
            candidate,
            now=current_time,
            source_type=source_type,
            source_id=source_id,
        )
        await session.flush()
        return FactResolution(same_active, "merged", "same_value")

    if not current:
        row = _new_row(
            account_id=account_id,
            subject=subject,
            candidate=candidate,
            effective=effective,
            now=current_time,
            source_type=source_type,
            source_id=source_id,
            status="active",
            relation_confidence=0.9,
        )
        session.add(row)
        await session.flush()
        return FactResolution(row, "created", "new_slot_value")

    new_authority = _source_authority(source_type)
    current_authority = max((row.source_authority or 0.0) for row in current)
    relation_confidence = 0.9 if _explicit_update(user_text) else 0.6

    if candidate.hedged or candidate.time_precision == "unknown" or relation_confidence < 0.7:
        if new_authority + 1e-9 < current_authority:
            row = _new_row(
                account_id=account_id,
                subject=subject,
                candidate=candidate,
                effective=effective,
                now=current_time,
                source_type=source_type,
                source_id=source_id,
                status="conflicted",
                relation_confidence=relation_confidence,
            )
            session.add(row)
            await session.flush()
            return FactResolution(row, "conflicted", "lower_authority")
        for row in current:
            row.status = "conflicted"
            row.superseded_at = current_time
        row = _new_row(
            account_id=account_id,
            subject=subject,
            candidate=candidate,
            effective=effective,
            now=current_time,
            source_type=source_type,
            source_id=source_id,
            status="conflicted",
            relation_confidence=relation_confidence,
        )
        session.add(row)
        await session.flush()
        return FactResolution(row, "conflicted", "ambiguous_overlap")

    row = _new_row(
        account_id=account_id,
        subject=subject,
        candidate=candidate,
        effective=effective,
        now=current_time,
        source_type=source_type,
        source_id=source_id,
        status="active",
        relation_confidence=relation_confidence,
    )
    session.add(row)
    await session.flush()
    for old in current:
        old.status = "superseded"
        old.valid_until = effective
        old.superseded_at = current_time
        old.superseded_by = row.id
    await session.flush()
    return FactResolution(row, "replaced", "explicit_update")


def _about_key(kind: str, text: str) -> str:
    return hashlib.sha256(f"{kind}:{_normalized(text)}".encode()).hexdigest()


async def resolve_about_item(
    session: AsyncSession,
    account_id: str,
    *,
    kind: str,
    text: str,
    source_type: str,
    source_id: str,
    now: datetime | None = None,
    confidence: float = 0.9,
    importance: float = 0.6,
) -> MemoryItem:
    current_time = now or utcnow()
    clean = " ".join(text.split())[:500]
    if not clean:
        raise FactRejected("empty_about_text")
    key = _about_key(kind, clean)
    row = await session.scalar(
        select(MemoryItem).where(
            MemoryItem.account_id == account_id,
            MemoryItem.scope == "about",
            MemoryItem.kind == kind,
            MemoryItem.canonical_key == key,
            MemoryItem.deleted_at.is_(None),
        )
    )
    if row is not None:
        row.text = clean
        row.source_type = source_type
        row.source_id = source_id
        row.confidence = max(row.confidence, confidence)
        row.importance = max(row.importance, importance)
        row.mention_count += 1
        row.last_seen_at = current_time
        row.status = "active"
        row.valid_from = row.valid_from or current_time
        row.subject_type = "learner"
        row.subject_key = "learner"
        row.subject_label = "learner"
        row.predicate = f"about:{kind}"
        row.value = clean
        row.time_precision = "unknown"
        row.recorded_at = row.recorded_at or current_time
        row.evidence = clean
        row.source_authority = 1.0
        row.relation_confidence = 1.0
        await session.flush()
        return row

    row = MemoryItem(
        account_id=account_id,
        scope="about",
        kind=kind,
        text=clean,
        canonical_key=key,
        source_type=source_type,
        source_id=source_id,
        confidence=confidence,
        importance=importance,
        mention_count=1,
        first_seen_at=current_time,
        last_seen_at=current_time,
        status="active",
        subject_type="learner",
        subject_key="learner",
        subject_label="learner",
        predicate=f"about:{kind}",
        value=clean,
        time_precision="unknown",
        recorded_at=current_time,
        evidence=clean,
        source_authority=1.0,
        relation_confidence=1.0,
        valid_from=current_time,
    )
    session.add(row)
    await session.flush()
    return row


async def update_about_item(
    session: AsyncSession,
    item: MemoryItem,
    *,
    kind: str,
    text: str,
    now: datetime | None = None,
) -> MemoryItem:
    current_time = now or utcnow()
    clean = " ".join(text.split())[:500]
    if not clean:
        raise FactRejected("empty_about_text")
    item.kind = kind
    item.text = clean
    item.canonical_key = _about_key(kind, clean)
    item.updated_at = current_time
    item.subject_type = "learner"
    item.subject_key = "learner"
    item.subject_label = "learner"
    item.predicate = f"about:{kind}"
    item.value = clean
    item.time_precision = "unknown"
    item.evidence = clean
    await session.flush()
    return item


async def delete_about_item(
    session: AsyncSession,
    item: MemoryItem,
    *,
    now: datetime | None = None,
) -> None:
    item.deleted_at = now or utcnow()
    await session.flush()


async def get_current_facts(
    session: AsyncSession,
    account_id: str,
    *,
    now: datetime | None = None,
    limit: int = 20,
) -> list[MemoryItem]:
    current_time = now or utcnow()
    rows = await session.scalars(
        select(MemoryItem)
        .where(
            MemoryItem.account_id == account_id,
            MemoryItem.status == "active",
            MemoryItem.deleted_at.is_(None),
            MemoryItem.subject_key.is_not(None),
            MemoryItem.predicate.is_not(None),
            (MemoryItem.valid_from.is_(None)) | (MemoryItem.valid_from <= current_time),
            (MemoryItem.valid_until.is_(None)) | (MemoryItem.valid_until > current_time),
        )
        .order_by(MemoryItem.subject_key, MemoryItem.predicate, MemoryItem.valid_from)
        .limit(limit)
    )
    return list(rows)


async def get_relevant_history(
    session: AsyncSession,
    account_id: str,
    *,
    query: str,
    now: datetime | None = None,
    limit: int = 3,
) -> list[MemoryItem]:
    predicates = detect_predicates(query)
    if not predicates and not has_temporal_cue(query):
        return []
    statement = select(MemoryItem).where(
        MemoryItem.account_id == account_id,
        MemoryItem.status == "superseded",
        MemoryItem.deleted_at.is_(None),
        MemoryItem.subject_key.is_not(None),
        MemoryItem.predicate.is_not(None),
        MemoryItem.valid_until.is_not(None),
    )
    if predicates:
        statement = statement.where(MemoryItem.predicate.in_(predicates))
    rows = await session.scalars(statement.order_by(MemoryItem.valid_until.desc()).limit(limit))
    return list(rows)


def _format_time(value: datetime | None, precision: str) -> str:
    if value is None:
        return "unknown"
    if precision == "year":
        return value.strftime("%Y")
    if precision == "month":
        return value.strftime("%Y-%m")
    if precision == "day":
        return value.strftime("%Y-%m-%d")
    return value.strftime("%Y-%m")


def format_current_fact(row: MemoryItem) -> str:
    since = _format_time(row.valid_from, row.time_precision)
    if row.valid_from is None:
        return f"- {row.predicate}: {row.value}"
    return f"- {row.predicate}: {row.value} (since {since})"


def format_history_fact(row: MemoryItem) -> str:
    start = _format_time(row.valid_from, row.time_precision)
    end = _format_time(row.valid_until, row.time_precision)
    return f"- {row.predicate}: {row.value} ({start} to {end})"


def format_facts_context(
    current: list[MemoryItem],
    history: list[MemoryItem] | None = None,
) -> str:
    lines: list[str] = []
    if current:
        lines.append("Current facts:")
        lines.extend(format_current_fact(row) for row in current)
    if history:
        if lines:
            lines.append("")
        lines.append("Relevant history:")
        lines.extend(format_history_fact(row) for row in history)
    return "\n".join(lines)


def decide_reply_mode(
    user_text: str,
    *,
    candidate: FactCandidate | None,
    current_facts: list[MemoryItem],
) -> ReplyMode:
    if has_temporal_cue(user_text):
        return "recall_history"
    if candidate is None:
        return "acknowledge"
    if candidate.intent == "retract":
        return "confirm_update"
    target = next(
        (
            row
            for row in current_facts
            if row.subject_key is not None
            and row.subject_key
            == (
                candidate.subject_key
                if candidate.subject_key and candidate.subject_key.startswith("relation:")
                else candidate.subject_key
            )
            and row.predicate == candidate.predicate
        ),
        None,
    )
    if target is None or _values_equal(target.value, candidate.value):
        return "acknowledge"
    if _explicit_update(user_text):
        return "confirm_update"
    return "clarify"
