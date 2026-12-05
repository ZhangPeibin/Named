from datetime import datetime

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from config import Settings
from memory.agent import FactExtractionOutput
from memory.facts import (
    FactCandidate,
    FactRejected,
    decide_reply_mode,
    delete_about_item,
    format_current_fact,
    format_facts_context,
    format_history_fact,
    get_current_facts,
    get_relevant_history,
    normalize_subject,
    resolve_about_item,
    resolve_fact,
    update_about_item,
)
from memory.ingest import extract_and_record_turn
from models import Base

ACCOUNT = "account-1"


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
async def session(session_factory):
    async with session_factory() as db_session:
        yield db_session


def fact(
    *,
    value: str,
    evidence: str,
    effective_time: datetime | None = None,
    time_precision: str = "month",
    subject_type: str = "learner",
    subject_key: str = "learner",
    subject_label: str = "learner",
    subject_mention: str | None = None,
    predicate: str = "residence",
    hedged: bool = False,
    intent: str = "assert",
) -> FactCandidate:
    return FactCandidate(
        subject_type=subject_type,
        subject_key=subject_key,
        subject_label=subject_label,
        subject_mention=subject_mention,
        predicate=predicate,
        value=value,
        effective_time=effective_time,
        time_precision=time_precision,
        evidence=evidence,
        hedged=hedged,
        intent=intent,
    )


async def resolve(session, candidate, *, user_text, source_id, now):
    return await resolve_fact(
        session,
        ACCOUNT,
        candidate,
        user_text=user_text,
        source_type="conversation_message",
        source_id=source_id,
        now=now,
    )


async def test_move_preserves_history(session) -> None:
    first = fact(
        value="Shenzhen",
        evidence="I live in Shenzhen.",
        effective_time=datetime(2025, 1, 1),
    )
    created = await resolve(
        session,
        first,
        user_text="I live in Shenzhen.",
        source_id="message-1",
        now=datetime(2025, 1, 15),
    )
    assert created.outcome == "created"

    second = fact(
        value="Shanghai",
        evidence="I moved to Shanghai last month.",
        effective_time=datetime(2026, 11, 1),
    )
    replaced = await resolve(
        session,
        second,
        user_text="I moved to Shanghai last month.",
        source_id="message-2",
        now=datetime(2026, 11, 5),
    )
    assert replaced.outcome == "replaced"
    await session.commit()

    current = await get_current_facts(session, ACCOUNT, now=datetime(2026, 12, 5))
    assert [row.value for row in current] == ["Shanghai"]
    assert current[0].valid_from == datetime(2026, 11, 1)

    history = await get_relevant_history(
        session,
        ACCOUNT,
        query="Where did I live before?",
        now=datetime(2026, 12, 5),
    )
    assert [row.value for row in history] == ["Shenzhen"]
    assert history[0].valid_until == datetime(2026, 11, 1)

    assert "Current facts:" in format_facts_context(current, history)
    assert "residence: Shanghai (since 2026-11)" in format_current_fact(current[0])
    assert "residence: Shenzhen (2025-01 to 2026-11)" in format_history_fact(history[0])


async def test_cross_subject_does_not_conflict(session) -> None:
    learner = fact(
        value="Shanghai",
        evidence="I live in Shanghai.",
        effective_time=datetime(2026, 1, 1),
    )
    await resolve(
        session,
        learner,
        user_text="I live in Shanghai.",
        source_id="message-1",
        now=datetime(2026, 1, 5),
    )

    sister = fact(
        value="Shanghai",
        evidence="My sister lives in Shanghai.",
        effective_time=datetime(2026, 1, 1),
        subject_type="relation",
        subject_key="relation:sister",
        subject_label="my sister",
        subject_mention="My sister",
    )
    await resolve(
        session,
        sister,
        user_text="My sister lives in Shanghai.",
        source_id="message-2",
        now=datetime(2026, 1, 5),
    )
    await session.commit()

    current = await get_current_facts(session, ACCOUNT, now=datetime(2026, 2, 1))
    assert sorted(row.subject_key for row in current) == [
        "learner",
        "relation:sister:unspecified",
    ]


async def test_ambiguous_contradiction_marks_both_conflicted(session) -> None:
    first = fact(
        value="Shanghai",
        evidence="I live in Shanghai.",
        effective_time=datetime(2026, 1, 1),
    )
    await resolve(
        session,
        first,
        user_text="I live in Shanghai.",
        source_id="message-1",
        now=datetime(2026, 1, 5),
    )

    second = fact(
        value="Shenzhen",
        evidence="I live in Shenzhen.",
        time_precision="unknown",
    )
    result = await resolve(
        session,
        second,
        user_text="I live in Shenzhen.",
        source_id="message-2",
        now=datetime(2026, 2, 5),
    )
    assert result.outcome == "conflicted"
    await session.commit()

    current = await get_current_facts(session, ACCOUNT, now=datetime(2026, 2, 6))
    assert current == []


async def test_lower_authority_cannot_replace_user_fact(session) -> None:
    first = fact(
        value="Shanghai",
        evidence="I live in Shanghai.",
        effective_time=datetime(2026, 1, 1),
    )
    await resolve(
        session,
        first,
        user_text="I live in Shanghai.",
        source_id="message-1",
        now=datetime(2026, 1, 5),
    )

    inferred = fact(
        value="Shenzhen",
        evidence="I live in Shenzhen.",
        time_precision="unknown",
    )
    result = await resolve_fact(
        session,
        ACCOUNT,
        inferred,
        user_text="I live in Shenzhen.",
        source_type="ai_inference",
        source_id="inference-1",
        now=datetime(2026, 2, 5),
    )
    assert result.outcome == "conflicted"
    await session.commit()

    current = await get_current_facts(session, ACCOUNT, now=datetime(2026, 2, 6))
    assert [row.value for row in current] == ["Shanghai"]


async def test_rejects_missing_evidence(session) -> None:
    candidate = fact(value="Shenzhen", evidence="I live in Shenzhen.")

    with pytest.raises(FactRejected) as error:
        await resolve(
            session,
            candidate,
            user_text="I live in Shanghai.",
            source_id="message-1",
            now=datetime(2026, 1, 5),
        )

    assert error.value.reason == "evidence_not_found"


async def test_reply_mode(session) -> None:
    first = fact(
        value="Shanghai",
        evidence="I live in Shanghai.",
        effective_time=datetime(2026, 1, 1),
    )
    await resolve(
        session,
        first,
        user_text="I live in Shanghai.",
        source_id="message-1",
        now=datetime(2026, 1, 5),
    )
    await session.commit()
    current = await get_current_facts(session, ACCOUNT, now=datetime(2026, 2, 1))

    ambiguous = fact(
        value="Shenzhen",
        evidence="I live in Shenzhen.",
        time_precision="unknown",
    )
    assert (
        decide_reply_mode(
            "I live in Shenzhen.",
            candidate=ambiguous,
            current_facts=current,
        )
        == "clarify"
    )

    explicit = fact(
        value="Shenzhen",
        evidence="I moved to Shenzhen.",
        effective_time=datetime(2026, 2, 1),
    )
    assert (
        decide_reply_mode(
            "I moved to Shenzhen.",
            candidate=explicit,
            current_facts=current,
        )
        == "confirm_update"
    )

    assert (
        decide_reply_mode(
            "Where did I live before?",
            candidate=None,
            current_facts=current,
        )
        == "recall_history"
    )
    assert (
        decide_reply_mode(
            "How are you?",
            candidate=None,
            current_facts=current,
        )
        == "acknowledge"
    )


async def test_normalizes_subjects(session) -> None:
    sister = fact(
        value="Shanghai",
        evidence="My sister lives in Shanghai.",
        subject_type="relation",
        subject_key="relation:sister",
        subject_label="my sister",
        subject_mention="My sister",
    )
    normalized = await normalize_subject(session, ACCOUNT, sister)
    assert normalized.key == "relation:sister:unspecified"

    companion = fact(
        value="fish",
        evidence="You like fish.",
        subject_type="companion",
        subject_key="companion",
        subject_label="you",
        subject_mention="You",
        predicate="preference",
    )
    normalized = await normalize_subject(session, ACCOUNT, companion)
    assert normalized.key == "companion"

    person = fact(
        value="Shanghai",
        evidence="Alice lives in Shanghai.",
        subject_type="named_person",
        subject_key="person:Alice",
        subject_label="Alice",
        subject_mention="Alice",
    )
    normalized = await normalize_subject(session, ACCOUNT, person)
    assert normalized.key == "person:alice"


class FakeExtractor:
    def __init__(self, facts: list[FactCandidate]) -> None:
        self.facts = facts
        self.calls = 0

    async def extract(self, *, user_text: str, native_language: str, today=None):
        self.calls += 1
        return FactExtractionOutput(facts=self.facts)


async def test_ingest_turn_records_once(session_factory, monkeypatch) -> None:
    settings = Settings(auth_secret="test", memory_timeline_enabled=True)
    monkeypatch.setattr("memory.ingest.get_settings", lambda: settings)
    candidate = fact(
        value="Shenzhen",
        evidence="I live in Shenzhen.",
        effective_time=datetime(2025, 1, 1),
    )
    extractor = FakeExtractor([candidate])

    first = await extract_and_record_turn(
        ACCOUNT,
        "I live in Shenzhen.",
        "message-1",
        now=datetime(2025, 1, 15),
        session_factory=session_factory,
        extractor=extractor,
    )
    assert [result.outcome for result in first] == ["created"]

    second = await extract_and_record_turn(
        ACCOUNT,
        "I live in Shenzhen.",
        "message-1",
        now=datetime(2025, 1, 15),
        session_factory=session_factory,
        extractor=extractor,
    )
    assert [result.outcome for result in second] == ["duplicate"]

    async with session_factory() as db_session:
        current = await get_current_facts(
            db_session,
            ACCOUNT,
            now=datetime(2025, 2, 1),
        )
        assert [row.value for row in current] == ["Shenzhen"]


async def test_about_items_go_through_resolver(session) -> None:
    item = await resolve_about_item(
        session,
        ACCOUNT,
        kind="interest",
        text="gardening",
        source_type="onboarding",
        source_id="onboarding",
    )
    assert item.scope == "about"
    assert item.kind == "interest"
    assert item.text == "gardening"
    assert item.subject_key == "learner"
    assert item.predicate == "about:interest"
    assert item.value == "gardening"
    assert item.evidence == "gardening"

    same = await resolve_about_item(
        session,
        ACCOUNT,
        kind="interest",
        text="gardening",
        source_type="user_edit",
        source_id="user_edit",
    )
    assert same.id == item.id
    assert same.mention_count == 2

    updated = await update_about_item(
        session,
        item,
        kind="preference",
        text="quiet mornings",
    )
    assert updated.kind == "preference"
    assert updated.text == "quiet mornings"
    assert updated.predicate == "about:preference"
    assert updated.value == "quiet mornings"

    await delete_about_item(session, updated)
    assert updated.deleted_at is not None
