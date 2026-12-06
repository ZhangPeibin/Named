import pytest
import pytest_asyncio
from sqlalchemy import select
from streaming import final_response
from test_discovery import FakeTTSProvider, bearer, discovery_client, request_and_verify

from daily.agent import get_daily_stream_agent
from daily.schemas import DailyReadAgentOutput
from daily.translation_agent import get_daily_translation_agent
from main import app
from models import DailyReading, MemoryItem
from tts.timed_provider import TimedSpeechResult, TimedWord, get_timed_speech_provider


class FakeDailyReadAgent:
    def __init__(self) -> None:
        self.calls: list[tuple[list[str], str]] = []
        self.contexts: list[str] = []

    async def write(
        self,
        *,
        target_words: list[str],
        native_language: str,
        theme: str,
        learner_context: str,
    ) -> DailyReadAgentOutput:
        self.calls.append((target_words, native_language))
        self.contexts.append(learner_context)
        words = ", ".join(target_words)
        return DailyReadAgentOutput(
            title="A Quiet Morning",
            passage=(
                "Today I noticed a small thing near the window. "
                "I stopped to look at it and felt quiet. "
                f"The words {words} came to mind as I watched the light move."
            ),
            target_words=target_words[:3],
            question="What did you notice today?",
        )


class FakeDailyStreamAdapter:
    def __init__(self, agent: FakeDailyReadAgent) -> None:
        self.agent = agent

    async def stream_write(
        self,
        *,
        target_words: list[str],
        native_language: str,
        theme: str,
        learner_context: str,
        emit,
    ) -> DailyReadAgentOutput:
        output = await self.agent.write(
            target_words=target_words,
            native_language=native_language,
            theme=theme,
            learner_context=learner_context,
        )
        await emit(output.passage)
        return output


class FakeDailyTranslationAgent:
    def __init__(self) -> None:
        self.calls: list[tuple[list[str], str]] = []

    async def translate(
        self,
        *,
        sentences: list[str],
        native_language: str,
    ) -> list[str]:
        self.calls.append((sentences, native_language))
        return [f"translation {index + 1}" for index, _ in enumerate(sentences)]


class FakeTimedSpeechProvider:
    async def synthesize(self, text: str, *, voice: str) -> TimedSpeechResult:
        return TimedSpeechResult(
            audio=b"fake-mp3",
            format="mp3",
            words=[
                TimedWord("Today", 0, 5, 0, 300),
                TimedWord("quiet", text.index("quiet"), text.index("quiet") + 5, 900, 1200),
            ],
        )


class FakeDiscoveryAgent:
    async def analyze(self, *args, **kwargs):
        raise AssertionError("discovery should not be called")


@pytest_asyncio.fixture
async def daily_env(tmp_path):
    tts = FakeTTSProvider()
    daily_agent = FakeDailyReadAgent()
    translation_agent = FakeDailyTranslationAgent()
    async with discovery_client(
        FakeDiscoveryAgent(),
        tts,
        str(tmp_path),
    ) as (http, sender, sessions, _discovery, _tts, _card, _lookup):
        app.dependency_overrides[get_daily_stream_agent] = lambda: FakeDailyStreamAdapter(
            daily_agent
        )
        app.dependency_overrides[get_daily_translation_agent] = lambda: translation_agent
        app.dependency_overrides[get_timed_speech_provider] = lambda: FakeTimedSpeechProvider()
        try:
            yield http, sender, daily_agent, translation_agent, tts, sessions
        finally:
            app.dependency_overrides.pop(get_daily_stream_agent, None)
            app.dependency_overrides.pop(get_daily_translation_agent, None)
            app.dependency_overrides.pop(get_timed_speech_provider, None)


DAILY_STREAM_ERRORS = {
    "ai_not_configured": 503,
    "agent_failed": 502,
    "daily_not_found": 404,
    "invalid_date": 400,
    "stream_failed": 502,
}


async def get_daily(http, *, headers=None, params=None):
    response = await http.get(
        "/api/v1/daily/read/stream",
        headers=headers,
        params=params,
    )
    return final_response(response, DAILY_STREAM_ERRORS)


@pytest.mark.asyncio
async def test_daily_read_is_created_once_per_day(daily_env) -> None:
    http, sender, agent, translation_agent, tts, _ = daily_env
    verified = await request_and_verify(http, sender, "daily@example.com")
    headers = bearer(verified["session_token"])

    first = await get_daily(http, headers=headers)
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["title"] == "A Quiet Morning"
    assert "quiet" in body["passage"]
    assert body["audio"]["status"] == "ready"
    assert body["words"]
    assert body["target_words"]
    assert agent.calls

    second = await get_daily(http, headers=headers)
    assert second.status_code == 200, second.text
    assert second.json()["passage"] == body["passage"]
    assert len(agent.calls) == 1
    assert body["completed"] is False
    assert body["streak"] == 0


@pytest.mark.asyncio
async def test_daily_read_requires_auth(daily_env) -> None:
    http, _, _, _, _, _ = daily_env
    response = await get_daily(http)
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_daily_translation_is_sentence_aligned_and_cached(daily_env) -> None:
    http, sender, _, translation_agent, _, _ = daily_env
    verified = await request_and_verify(http, sender, "daily-translation@example.com")
    headers = bearer(verified["session_token"])

    reading = await get_daily(http, headers=headers)
    assert reading.status_code == 200, reading.text

    first = await http.get("/api/v1/daily/read/translation", headers=headers)
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["language"] == "zh"
    assert len(body["lines"]) == 3
    assert body["lines"][0]["text"].startswith("Today I noticed")
    assert body["lines"][0]["translation"] == "translation 1"
    assert len(translation_agent.calls) == 1

    second = await http.get("/api/v1/daily/read/translation", headers=headers)
    assert second.status_code == 200, second.text
    assert second.json() == body
    assert len(translation_agent.calls) == 1


@pytest.mark.asyncio
async def test_daily_read_completion_is_idempotent(daily_env) -> None:
    http, sender, _, _, _, _ = daily_env
    verified = await request_and_verify(http, sender, "daily-complete@example.com")
    headers = bearer(verified["session_token"])

    reading = await get_daily(http, headers=headers)
    assert reading.status_code == 200, reading.text

    first = await http.post(
        "/api/v1/daily/read/complete",
        headers=headers,
        json={"duration_seconds": 126},
    )
    assert first.status_code == 200, first.text
    body = first.json()
    assert body["completed"] is True
    assert body["streak"] == 1
    assert body["word_count"] > 0
    assert body["duration_seconds"] == 126

    second = await http.post(
        "/api/v1/daily/read/complete",
        headers=headers,
        json={"duration_seconds": 300},
    )
    assert second.status_code == 200, second.text
    assert second.json()["duration_seconds"] == 126

    refreshed = await get_daily(http, headers=headers)
    assert refreshed.status_code == 200, refreshed.text
    assert refreshed.json()["completed"] is True
    assert refreshed.json()["streak"] == 1


@pytest.mark.asyncio
async def test_daily_read_can_be_opened_by_date(daily_env) -> None:
    http, sender, _, _, _, _ = daily_env
    verified = await request_and_verify(http, sender, "daily-date@example.com")
    headers = bearer(verified["session_token"])

    today = await get_daily(http, headers=headers)
    assert today.status_code == 200, today.text
    reading_date = today.json()["date"]

    historical = await get_daily(
        http,
        headers=headers,
        params={"date": reading_date},
    )
    assert historical.status_code == 200, historical.text
    assert historical.json()["passage"] == today.json()["passage"]

    invalid = await get_daily(
        http,
        headers=headers,
        params={"date": "not-a-date"},
    )
    assert invalid.status_code == 400
    assert invalid.json()["code"] == "invalid_date"


@pytest.mark.asyncio
async def test_daily_read_uses_learner_context_and_completion_writes_memory(daily_env) -> None:
    http, sender, agent, _, _, sessions = daily_env
    verified = await request_and_verify(http, sender, "daily-learner@example.com")
    headers = bearer(verified["session_token"])
    account_id = verified["account"]["id"]

    item = await http.post(
        "/api/v1/soul/items",
        headers=headers,
        json={"kind": "interest", "text": "gardening"},
    )
    assert item.status_code == 201, item.text

    reading = await get_daily(http, headers=headers)
    assert reading.status_code == 200, reading.text
    assert "gardening" in agent.contexts[-1]

    async with sessions() as session:
        stored = await session.scalar(
            select(DailyReading).where(DailyReading.account_id == account_id)
        )
    assert stored is not None
    assert stored.theme == "gardening"

    completed = await http.post(
        "/api/v1/daily/read/complete",
        headers=headers,
        json={"duration_seconds": 90},
    )
    assert completed.status_code == 200, completed.text

    target_words = reading.json()["target_words"]
    async with sessions() as session:
        rows = list(
            await session.scalars(select(MemoryItem).where(MemoryItem.account_id == account_id))
        )
    topics = [row for row in rows if row.kind == "topic"]
    words = [row for row in rows if row.kind == "word"]
    assert any(row.text == "gardening" for row in topics)
    assert {row.text for row in words} == set(target_words)
    assert all(row.mention_count == 1 for row in words)

    again = await http.post(
        "/api/v1/daily/read/complete",
        headers=headers,
        json={"duration_seconds": 120},
    )
    assert again.status_code == 200, again.text

    async with sessions() as session:
        rows = list(
            await session.scalars(select(MemoryItem).where(MemoryItem.account_id == account_id))
        )
    assert all(row.mention_count == 1 for row in rows)


class FakeDailyStreamAgent:
    def __init__(self) -> None:
        self.calls = 0

    async def stream_write(
        self,
        *,
        target_words,
        native_language,
        theme,
        learner_context,
        emit,
    ):
        self.calls += 1
        passage = (
            "Today I noticed a small thing near the window. I stopped to look at it and felt quiet."
        )
        for chunk in ("Today I noticed ", "a small thing near the window. ", "I felt quiet."):
            await emit(chunk)
        return DailyReadAgentOutput(
            title="A Quiet Morning",
            passage=passage,
            target_words=target_words[:3],
            question="What did you notice today?",
        )


@pytest.mark.asyncio
async def test_daily_read_sse_streams_passage(daily_env) -> None:
    http, sender, _agent, _translation, _tts, _sessions = daily_env
    stream_agent = FakeDailyStreamAgent()
    app.dependency_overrides[get_daily_stream_agent] = lambda: stream_agent
    try:
        verified = await request_and_verify(http, sender, "daily-stream@example.com")
        headers = bearer(verified["session_token"])

        body = ""
        async with http.stream(
            "GET",
            "/api/v1/daily/read/stream",
            headers=headers,
        ) as response:
            assert response.status_code == 200, response.text
            async for chunk in response.aiter_text():
                body += chunk

        assert "event: meta" in body
        assert "event: delta" in body
        assert "Today I noticed " in body
        assert "event: final" in body
        assert "event: done" in body
        assert stream_agent.calls == 1
    finally:
        app.dependency_overrides.pop(get_daily_stream_agent, None)
