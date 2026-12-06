import io
import logging
import wave
from contextlib import asynccontextmanager
from datetime import timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from streaming import final_response
from test_discovery import (
    FakeDiscoveryAgent,
    FakeEmailSender,
    FakeTTSProvider,
    bearer,
    request_and_verify,
    scene_output,
)

from clock import utcnow
from config import Settings, get_settings
from database import get_session
from discovery.agent import get_discovery_agent, get_discovery_stream_agent
from discovery.word_lookup_agent import get_word_lookup_agent
from experience.schemas import ExperienceCandidate, ExperienceExtraction
from experience.service import process_due_experience_jobs
from mailer import get_email_sender
from main import app
from models import (
    Base,
    Conversation,
    ErrorPattern,
    Experience,
    ExperienceJob,
    ExperienceSource,
    MemoryItem,
    WordProgress,
)
from sentence.agent import get_sentence_agent
from sentence.schemas import SentenceAgentOutput, SentenceChunk, SentenceKeyWord
from stt.deps import get_transcription_provider
from stt.provider import STTNoSpeech, STTNotConfigured
from talk.agent import (
    AgentFailed,
    get_help_agent,
    get_opener_agent,
    get_talk_stream_agent,
)
from talk.schemas import (
    Annotation,
    Correction,
    HelpSuggestion,
    MemoryCandidate,
    OpenerResponse,
    TalkResponse,
)
from tts.provider import get_tts_provider


def assert_problem(response, status_code: int, code: str, *, retry_after: bool = False) -> None:
    assert response.status_code == status_code, response.text
    assert response.headers["content-type"].startswith("application/problem+json")
    body = response.json()
    assert body["status"] == status_code
    assert body["code"] == code
    assert body["request_id"]
    assert response.headers["X-Request-ID"] == body["request_id"]
    if retry_after:
        assert int(response.headers["Retry-After"]) > 0


class FakeWordLookupAgent:
    async def resolve(self, *, text: str, native_language: str) -> str:
        assert native_language
        return "tree" if any("\u4e00" <= char <= "\u9fff" for char in text) else text


class FakeSentenceAgent:
    async def explain(self, *, text: str, native_language: str) -> SentenceAgentOutput:
        return SentenceAgentOutput(
            natural_english="I am happy today.",
            translation_native="我今天很开心。",
            explanation_native="这是一句表达今天心情的话。",
            grammar_notes="主语 + be 动词 + 形容词。",
            chunks=[
                SentenceChunk(
                    phrase="be happy",
                    meaning_native="开心",
                    example_en="I am happy.",
                )
            ],
            key_words=[
                SentenceKeyWord(
                    word="happy",
                    part_of_speech="adj.",
                    meaning_native="开心的",
                )
            ],
        )


class FakeTranscriptionProvider:
    async def transcribe_wav(self, audio: bytes) -> str:
        assert audio
        return "I saw a tree."


class NoSpeechTranscriptionProvider:
    async def transcribe_wav(self, audio: bytes) -> str:
        raise STTNoSpeech("No speech was recognized.")


class NotConfiguredTranscriptionProvider:
    async def transcribe_wav(self, audio: bytes) -> str:
        raise STTNotConfigured


class FakeExperienceAgent:
    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.fail = False
        self.extraction = ExperienceExtraction(
            life=ExperienceCandidate(
                summary="和女儿在公园的树荫下休息。",
                evidence_sequences=[1],
                related_terms=["tree"],
                confidence=0.9,
            ),
            learning=ExperienceCandidate(
                summary="练习了 tree 和 under the tree。",
                evidence_sequences=[1],
                related_terms=["under the tree"],
                confidence=0.8,
            ),
        )

    async def extract(self, **kwargs) -> ExperienceExtraction:
        self.calls.append(kwargs)
        if self.fail:
            raise RuntimeError("extraction failed")
        return self.extraction


class FakeDiscoveryStreamAgent:
    def __init__(self, agent) -> None:
        self.agent = agent

    async def analyze_stream(self, text, native_language, *, context=None, emit):
        return await self.agent.analyze(text, native_language, context=context)


class FakeTalkAgent:
    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.fail = False
        self.response = TalkResponse(
            reply="That sounds lovely. How do you take care of it?",
            native_reply="这听起来很可爱。你平时怎么照顾它？",
            corrections=[
                Correction(
                    original="I am grow mint on my balcony.",
                    suggestion="I am growing mint on my balcony.",
                    note="用现在进行时描述正在进行的动作。",
                    category="grammar",
                    pattern="verb_form",
                )
            ],
            annotations=[
                Annotation(
                    text="growing",
                    kind="word",
                    meaning_zh="种植；生长",
                )
            ],
            suggested_expressions=["I am growing mint on my balcony."],
        )

    async def respond(
        self,
        *,
        native_language: str,
        focus_context: str,
        learner_context: str,
        companion_context: str,
        history: list[dict[str, str]],
        user_text: str,
    ) -> TalkResponse:
        self.calls.append(
            {
                "native_language": native_language,
                "focus_context": focus_context,
                "learner_context": learner_context,
                "companion_context": companion_context,
                "history": history,
                "user_text": user_text,
            }
        )
        if self.fail:
            raise AgentFailed("provider failed")
        return self.response

    async def stream(
        self,
        *,
        native_language: str,
        focus_context: str,
        learner_context: str,
        companion_context: str,
        history: list[dict[str, str]],
        user_text: str,
        emit,
    ) -> TalkResponse:
        response = await self.respond(
            native_language=native_language,
            focus_context=focus_context,
            learner_context=learner_context,
            companion_context=companion_context,
            history=history,
            user_text=user_text,
        )
        await emit(response.reply)
        return response


class FakeHelpAgent:
    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.response = HelpSuggestion(
            natural_english="I want to say this tree is beautiful.",
            note="更自然的口语表达。",
            alternatives=["This tree is beautiful."],
        )

    async def suggest(
        self,
        *,
        native_language: str,
        focus_context: str,
        learner_context: str,
        companion_context: str,
        history: list[dict[str, str]],
        user_text: str,
    ) -> HelpSuggestion:
        self.calls.append(
            {
                "native_language": native_language,
                "focus_context": focus_context,
                "learner_context": learner_context,
                "companion_context": companion_context,
                "history": history,
                "user_text": user_text,
            }
        )
        return self.response


class FakeOpenerAgent:
    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.response = OpenerResponse(
            reply="What do you want to say about this tree?",
            native_reply="关于这棵树，你想说点什么？",
        )

    async def open(
        self,
        *,
        native_language: str,
        focus_context: str,
        learner_context: str,
        companion_name: str | None,
        companion_gender: str | None,
        companion_hobby: str | None,
        first_conversation: bool,
    ) -> OpenerResponse:
        self.calls.append(
            {
                "native_language": native_language,
                "focus_context": focus_context,
                "learner_context": learner_context,
                "companion_name": companion_name,
                "companion_gender": companion_gender,
                "companion_hobby": companion_hobby,
                "first_conversation": first_conversation,
            }
        )
        return self.response


@asynccontextmanager
async def talk_client(
    discovery_agent: FakeDiscoveryAgent,
    talk_agent: FakeTalkAgent,
    tts: FakeTTSProvider,
    media_root: str,
    talk_limit: int = 1000,
    discover_limit: int = 1000,
    help_agent: FakeHelpAgent | None = None,
):
    settings = Settings(
        auth_secret="test-secret",
        auth_code_resend_cooldown_seconds=0,
        auth_code_max_per_hour=1000,
        ai_model="deepseek:deepseek-flash",
        ai_prompt_version="discover-v1",
        tts_model="qwen-audio-3.1-tts-plus",
        tts_voice_us="longanfengyue_v3.1",
        tts_voice_uk="longanfengyue_v3.1",
        tts_voice_talk="longanfengyue_v3.1",
        tts_format="mp3",
        tts_rate=1.0,
        talk_audio_ttl_seconds=604800,
        experience_debounce_seconds=0,
        dashscope_api_key=None,
        media_root=media_root,
        media_url_prefix="/api/v1/audio",
        rate_limit_talk_per_minute=talk_limit,
        rate_limit_discover_per_minute=discover_limit,
    )
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_session():
        async with session_factory() as session:
            yield session

    sender = FakeEmailSender()
    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_email_sender] = lambda: sender
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_discovery_agent] = lambda: discovery_agent
    app.dependency_overrides[get_discovery_stream_agent] = lambda: FakeDiscoveryStreamAgent(
        discovery_agent
    )
    app.dependency_overrides[get_talk_stream_agent] = lambda: talk_agent
    app.dependency_overrides[get_help_agent] = lambda: help_agent or FakeHelpAgent()
    app.dependency_overrides[get_word_lookup_agent] = lambda: FakeWordLookupAgent()
    app.dependency_overrides[get_sentence_agent] = lambda: FakeSentenceAgent()
    app.dependency_overrides[get_transcription_provider] = lambda: FakeTranscriptionProvider()
    app.dependency_overrides[get_tts_provider] = lambda: tts

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client, sender, session_factory
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest_asyncio.fixture
async def talk_env(tmp_path):
    discovery_agent = FakeDiscoveryAgent()
    talk_agent = FakeTalkAgent()
    tts = FakeTTSProvider()
    async with talk_client(discovery_agent, talk_agent, tts, str(tmp_path)) as (
        http,
        sender,
        sessions,
    ):
        yield http, sender, sessions, discovery_agent, talk_agent, tts


TALK_STREAM_ERRORS = {
    "conversation_not_found": 404,
    "conversation_ended": 409,
    "transcript_unconfirmed": 400,
    "talk_agent_failed": 502,
    "ai_not_configured": 503,
    "stream_failed": 502,
}


async def post_turn(http, url: str, **kwargs) -> Response:
    response = await http.post(url.replace("/messages", "/messages/stream"), **kwargs)
    return final_response(response, TALK_STREAM_ERRORS)


DISCOVERY_STREAM_ERRORS = {
    "input_required": 400,
    "ai_not_configured": 503,
    "agent_failed": 502,
    "stream_failed": 502,
}


async def post_discovery(http, url: str = "/api/v1/discoveries", **kwargs) -> Response:
    response = await http.post(url + "/stream", **kwargs)
    return final_response(response, DISCOVERY_STREAM_ERRORS)


async def create_word(http, sender, email: str) -> tuple[dict, dict[str, str], str]:
    verified = await request_and_verify(http, sender, email)
    headers = bearer(verified["session_token"])
    response = await post_discovery(
        http,
        "/api/v1/discoveries",
        headers=headers,
        data={"text": "树"},
    )
    assert response.status_code == 200, response.text
    return verified, headers, response.json()["word_id"]


async def create_conversation(http, headers, word_id: str) -> str:
    response = await http.post(
        "/api/v1/conversations",
        headers=headers,
        json={"focus_type": "word", "focus_id": word_id},
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


@pytest.mark.asyncio
async def test_opener_is_persisted_and_idempotent(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    opener = FakeOpenerAgent()
    app.dependency_overrides[get_opener_agent] = lambda: opener
    try:
        _, headers, word_id = await create_word(http, sender, "opener@example.com")
        conversation_id = await create_conversation(http, headers, word_id)

        response = await http.post(
            f"/api/v1/conversations/{conversation_id}/opener",
            headers=headers,
        )
        assert response.status_code == 200, response.text
        body = response.json()
        assert body["role"] == "assistant"
        assert body["text"] == "What do you want to say about this tree?"
        assert body["native_text"] == "关于这棵树，你想说点什么？"

        again = await http.post(
            f"/api/v1/conversations/{conversation_id}/opener",
            headers=headers,
        )
        assert again.status_code == 200, again.text
        assert again.json()["id"] == body["id"]

        conversation = await http.get(
            f"/api/v1/conversations/{conversation_id}",
            headers=headers,
        )
        messages = conversation.json()["messages"]
        assert len(messages) == 1
        assert messages[0]["role"] == "assistant"
        assert opener.calls[0]["first_conversation"] is True
        assert opener.calls[0]["companion_name"] is None
    finally:
        app.dependency_overrides.pop(get_opener_agent, None)


@pytest.mark.asyncio
async def test_opener_first_flag_uses_named_at(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    opener = FakeOpenerAgent()
    app.dependency_overrides[get_opener_agent] = lambda: opener
    try:
        _, headers, word_id = await create_word(http, sender, "named@example.com")
        named = await http.patch(
            "/api/v1/companion",
            headers=headers,
            json={"name": "Momo"},
        )
        assert named.status_code == 200, named.text

        first_id = await create_conversation(http, headers, word_id)
        first = await http.post(
            f"/api/v1/conversations/{first_id}/opener",
            headers=headers,
        )
        assert first.status_code == 200, first.text

        second_id = await create_conversation(http, headers, word_id)
        second = await http.post(
            f"/api/v1/conversations/{second_id}/opener",
            headers=headers,
        )
        assert second.status_code == 200, second.text

        assert opener.calls[0]["first_conversation"] is True
        assert opener.calls[1]["first_conversation"] is False
    finally:
        app.dependency_overrides.pop(get_opener_agent, None)


@pytest.mark.asyncio
async def test_create_conversation_and_send_message(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "talk@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={
            "client_message_id": "m1",
            "text": "I am grow mint on my balcony.",
        },
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["save_status"] == "saved"
    assert body["user_message"]["text"] == "I am grow mint on my balcony."
    assert body["assistant_message"]["text"].startswith("That sounds lovely")
    assert body["user_message"]["corrections"][0]["suggestion"] == (
        "I am growing mint on my balcony."
    )
    assert body["assistant_message"]["annotations"][0]["text"] == "growing"
    assert body["assistant_message"]["audio"]["status"] == "ready"
    assert body["assistant_message"]["native_text"].startswith("这听起来")
    assert agent.calls[-1]["native_language"] == "zh"
    assert "tree" in agent.calls[-1]["focus_context"]

    detail = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
    )
    assert detail.status_code == 200
    assert detail.json()["title"] == "tree"
    assert len(detail.json()["messages"]) == 2


@pytest.mark.asyncio
async def test_identity_memory_is_saved_to_about(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "identity@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    agent.response.memories = [
        MemoryCandidate(kind="identity", text="my name is Li", confidence=0.95),
    ]

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "identity-1", "text": "My name is Li."},
    )
    assert response.status_code == 200, response.text

    soul = await http.get("/api/v1/soul", headers=headers)
    assert soul.status_code == 200, soul.text
    items = soul.json()["items"]
    assert any(item["kind"] == "identity" and "Li" in item["text"] for item in items)


@pytest.mark.asyncio
async def test_talk_can_rename_companion(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "rename@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    agent.response.companion_name = "Momo"

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "rename-1", "text": "Call yourself Momo."},
    )
    assert response.status_code == 200, response.text
    assert response.json()["companion_name"] == "Momo"

    companion = await http.get("/api/v1/companion", headers=headers)
    assert companion.status_code == 200, companion.text
    assert companion.json()["name"] == "Momo"


@pytest.mark.asyncio
async def test_used_word_is_recorded_in_progress(talk_env) -> None:
    http, sender, sessions, _, _, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "usage@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={
            "client_message_id": "usage-1",
            "text": "We rested under a tree yesterday.",
        },
    )
    assert response.status_code == 200, response.text

    async with sessions() as session:
        progress = await session.scalar(select(WordProgress).where(WordProgress.word_id == word_id))
    assert progress is not None
    assert progress.used_count == 1
    assert progress.last_used_at is not None

    words = (await http.get("/api/v1/words", headers=headers)).json()["words"]
    assert words[0]["used_count"] == 1


@pytest.mark.asyncio
async def test_word_usage_requires_a_whole_word(talk_env) -> None:
    http, sender, sessions, _, _, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "usage-boundary@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    for index, text in enumerate(
        ["The treehouse is big.", "Two trees stand there.", "I like this podcast."]
    ):
        response = await post_turn(
            http,
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers,
            json={"client_message_id": f"boundary-{index}", "text": text},
        )
        assert response.status_code == 200, response.text

    async with sessions() as session:
        progress = await session.scalar(select(WordProgress).where(WordProgress.word_id == word_id))
    assert progress is None or progress.used_count == 0


@pytest.mark.asyncio
async def test_scene_conversation_does_not_record_word_usage(talk_env) -> None:
    http, sender, sessions, discovery_agent, _, _ = talk_env
    discovery_agent.output = scene_output()
    verified = await request_and_verify(http, sender, "usage-scene@example.com")
    headers = bearer(verified["session_token"])

    created = await post_discovery(
        http,
        "/api/v1/discoveries",
        headers=headers,
        data={"text": "今天在公园里和女儿休息了一会儿"},
    )
    discovery_id = created.json()["id"]
    await http.post(
        f"/api/v1/discoveries/{discovery_id}/focus",
        headers=headers,
        json={"whole_scene": True},
    )
    conversation = await http.post(
        "/api/v1/conversations",
        headers=headers,
        json={"focus_type": "scene", "focus_id": discovery_id},
    )
    conversation_id = conversation.json()["id"]

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "scene-usage", "text": "I sat under the tree."},
    )
    assert response.status_code == 200, response.text

    async with sessions() as session:
        used = list(await session.scalars(select(WordProgress).where(WordProgress.used_count > 0)))
    assert used == []


@pytest.mark.asyncio
async def test_conversation_can_disable_memory(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "memory-toggle@example.com")
    headers = bearer(verified["session_token"])
    item = await http.post(
        "/api/v1/soul/items",
        headers=headers,
        json={"kind": "interest", "text": "gardening"},
    )
    assert item.status_code == 201

    created = await post_discovery(
        http, "/api/v1/discoveries", headers=headers, data={"text": "树"}
    )
    word_id = created.json()["word_id"]
    conversation_id = await create_conversation(http, headers, word_id)

    first = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "memory-1", "text": "Look at this tree."},
    )
    assert first.status_code == 200, first.text
    assert "gardening" in agent.calls[-1]["learner_context"]

    patched = await http.patch(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
        json={"use_memory": False},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["use_memory"] is False

    second = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "memory-2", "text": "The leaves are green."},
    )
    assert second.status_code == 200, second.text
    assert "gardening" not in agent.calls[-1]["learner_context"]


@pytest.mark.asyncio
async def test_soul_auto_extract_can_be_disabled(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "auto-extract@example.com")
    headers = bearer(verified["session_token"])

    soul = await http.get("/api/v1/soul", headers=headers)
    assert soul.status_code == 200
    assert soul.json()["profile"]["auto_extract"] is True

    patched = await http.patch(
        "/api/v1/soul",
        headers=headers,
        json={"auto_extract": False},
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["profile"]["auto_extract"] is False


@pytest.mark.asyncio
async def test_message_idempotency(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "idempotent@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    payload = {
        "client_message_id": "same-message",
        "text": "I am growing mint on my balcony.",
    }

    first = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json=payload,
    )
    second = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json=payload,
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["assistant_message"]["id"] == second.json()["assistant_message"]["id"]

    detail = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
    )
    assert len(detail.json()["messages"]) == 2


@pytest.mark.asyncio
async def test_agent_failure_then_retry(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "retry@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    payload = {"client_message_id": "retry-message", "text": "I like this tree."}

    agent.fail = True
    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json=payload,
    )
    assert_problem(response, 502, "talk_agent_failed")

    detail = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
    )
    messages = detail.json()["messages"]
    assert len(messages) == 1
    assert messages[0]["role"] == "user"
    user_id = messages[0]["id"]

    agent.fail = False
    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json=payload,
    )
    assert response.status_code == 200, response.text
    assert response.json()["user_message"]["id"] == user_id

    detail = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
    )
    assert len(detail.json()["messages"]) == 2


@pytest.mark.asyncio
async def test_tts_failure_does_not_block_reply(talk_env) -> None:
    http, sender, _, _, _, tts = talk_env
    _, headers, word_id = await create_word(http, sender, "talk-tts-fail@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    tts.fail = True

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "tts-fail", "text": "I like this tree."},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["assistant_message"]["text"]
    assert body["assistant_message"]["audio"] is None


@pytest.mark.asyncio
async def test_chinese_user_message_gets_english_hint(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "chinese-hint@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    agent.response.user_english = "I saw a tree."

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "zh-1", "text": "我看到一棵树。"},
    )
    assert response.status_code == 200, response.text
    user_message = response.json()["user_message"]
    assert user_message["text"] == "我看到一棵树。"
    assert user_message["english_text"] == "I saw a tree."

    detail = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
    )
    assert detail.status_code == 200
    assert detail.json()["messages"][0]["english_text"] == "I saw a tree."


@pytest.mark.asyncio
async def test_english_message_gets_complete_accurate_english(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "accurate-english@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    agent.response.user_english = "She goes to school."

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "accurate-english-1", "text": "She go to school."},
    )
    assert response.status_code == 200, response.text
    assert response.json()["user_message"]["english_text"] == "She goes to school."


@pytest.mark.asyncio
async def test_natural_english_does_not_get_duplicate_hint(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "natural-english@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    agent.response.user_english = "I saw a tree."

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "natural-english-1", "text": "I saw a tree."},
    )
    assert response.status_code == 200, response.text
    assert response.json()["user_message"]["english_text"] is None


@pytest.mark.asyncio
async def test_word_lookup_resolves_chinese_and_returns_word_details(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "lookup@example.com")
    headers = bearer(verified["session_token"])

    response = await http.get("/api/v1/words/lookup?text=树", headers=headers)
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["label_en"] == "tree"
    assert body["content"]["spelling"] == "tree"
    assert body["audio"]["us"]["status"] == "ready"

    response = await http.get("/api/v1/words/lookup?text=tree", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["label_en"] == "tree"


@pytest.mark.asyncio
async def test_looked_up_word_can_be_saved_to_words(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "save-lookup@example.com")
    headers = bearer(verified["session_token"])

    lookup = await http.get("/api/v1/words/lookup?text=tree", headers=headers)
    assert lookup.status_code == 200, lookup.text
    body = lookup.json()
    assert body["saved"] is False
    word_id = body["id"]

    words = await http.get("/api/v1/words", headers=headers)
    assert words.json()["stats"]["total"] == 0

    saved = await http.post(f"/api/v1/words/{word_id}/save", headers=headers)
    assert saved.status_code == 201, saved.text
    assert saved.json() == {"word_id": word_id, "label": "tree", "created": True}

    words = await http.get("/api/v1/words", headers=headers)
    assert words.json()["stats"]["total"] == 1
    assert words.json()["words"][0]["id"] == word_id
    assert words.json()["words"][0]["label_en"] == "tree"

    again = await http.post(f"/api/v1/words/{word_id}/save", headers=headers)
    assert again.status_code == 201, again.text
    assert again.json()["created"] is False
    words = await http.get("/api/v1/words", headers=headers)
    assert words.json()["stats"]["total"] == 1

    lookup = await http.get("/api/v1/words/lookup?text=tree", headers=headers)
    assert lookup.json()["saved"] is True


@pytest.mark.asyncio
async def test_sentence_lookup_and_speech(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "sentence@example.com")
    headers = bearer(verified["session_token"])

    response = await http.post(
        "/api/v1/sentences/lookup",
        headers=headers,
        json={"text": "我今天很开心"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["original"] == "我今天很开心"
    assert body["natural_english"] == "I am happy today."
    assert body["translation_native"] == "我今天很开心。"
    assert body["explanation_native"]
    assert body["chunks"][0]["phrase"] == "be happy"
    assert body["key_words"][0]["word"] == "happy"

    response = await http.post(
        "/api/v1/audio/speech",
        headers=headers,
        json={"text": "I am happy today."},
    )
    assert response.status_code == 200, response.text
    assert response.json()["status"] == "ready"
    assert response.json()["url"]


@pytest.mark.asyncio
async def test_challenge_lifecycle(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "challenge@example.com")
    headers = bearer(verified["session_token"])
    discovery = await post_discovery(
        http,
        "/api/v1/discoveries",
        headers=headers,
        data={"text": "树"},
    )
    assert discovery.status_code == 200
    discovery_id = discovery.json()["id"]

    response = await http.post(
        "/api/v1/challenges",
        headers=headers,
        json={
            "name": "身边的小发现",
            "planned_days": 2,
            "discovery_ids": [discovery_id],
        },
    )
    assert response.status_code == 201, response.text
    challenge = response.json()
    assert challenge["status"] == "active"
    assert challenge["total_count"] == 1
    assert challenge["items"][0]["focus_type"] == "word"
    assert challenge["items"][0]["title"] == "tree"
    challenge_id = challenge["id"]
    item_id = challenge["items"][0]["id"]

    second = await http.post(
        "/api/v1/challenges",
        headers=headers,
        json={
            "name": "Another",
            "planned_days": 7,
            "discovery_ids": [discovery_id],
        },
    )
    assert second.status_code == 201, second.text
    assert second.json()["status"] == "active"
    second_id = second.json()["id"]

    listing = await http.get("/api/v1/challenges", headers=headers)
    assert listing.status_code == 200
    active_ids = {c["id"] for c in listing.json()["items"] if c["status"] == "active"}
    assert {challenge_id, second_id}.issubset(active_ids)

    visited = await http.post(
        f"/api/v1/challenges/{challenge_id}/items/{item_id}/visited",
        headers=headers,
    )
    assert visited.status_code == 200, visited.text
    assert visited.json()["visited_count"] == 1

    ended = await http.post(f"/api/v1/challenges/{challenge_id}/end", headers=headers)
    assert ended.status_code == 200
    assert ended.json()["status"] == "ended"

    response = await http.get("/api/v1/challenges", headers=headers)
    assert response.status_code == 200
    by_id = {c["id"]: c for c in response.json()["items"]}
    assert by_id[challenge_id]["status"] == "ended"
    assert by_id[second_id]["status"] == "active"

    next_challenge = await http.post(
        "/api/v1/challenges",
        headers=headers,
        json={
            "name": "Next",
            "planned_days": 1,
            "discovery_ids": [discovery_id],
        },
    )
    assert next_challenge.status_code == 201


@pytest.mark.asyncio
async def test_voice_transcript_must_be_confirmed(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "voice@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={
            "client_message_id": "voice-1",
            "text": "I like this tree.",
            "source": "voice",
            "transcript_confirmed": False,
        },
    )
    assert response.status_code == 400
    assert response.json()["code"] == "transcript_unconfirmed"

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={
            "client_message_id": "voice-2",
            "text": "I like this tree.",
            "source": "voice",
            "transcript_confirmed": True,
        },
    )
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_conversation_is_isolated(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    _, first_headers, word_id = await create_word(http, sender, "owner@example.com")
    conversation_id = await create_conversation(http, first_headers, word_id)
    second = await request_and_verify(http, sender, "intruder@example.com")
    second_headers = bearer(second["session_token"])

    response = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=second_headers,
    )
    assert_problem(response, 404, "conversation_not_found")

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=second_headers,
        json={"client_message_id": "intruder", "text": "Hello."},
    )
    assert_problem(response, 404, "conversation_not_found")


@pytest.mark.asyncio
async def test_ended_conversation_rejects_messages(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "ended@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    response = await http.post(
        f"/api/v1/conversations/{conversation_id}/end",
        headers=headers,
    )
    assert response.status_code == 200
    assert response.json()["status"] == "ended"

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "after-end", "text": "Still there?"},
    )
    assert_problem(response, 409, "conversation_ended")


@pytest.mark.asyncio
async def test_scene_conversation_uses_scene_context(talk_env) -> None:
    http, sender, _, discovery_agent, talk_agent, _ = talk_env
    discovery_agent.output = scene_output()
    verified = await request_and_verify(http, sender, "scene-talk@example.com")
    headers = bearer(verified["session_token"])

    response = await post_discovery(
        http,
        "/api/v1/discoveries",
        headers=headers,
        data={"text": "今天在公园里和女儿休息了一会儿"},
    )
    assert response.status_code == 200
    discovery_id = response.json()["id"]

    response = await http.post(
        f"/api/v1/discoveries/{discovery_id}/focus",
        headers=headers,
        json={"whole_scene": True},
    )
    assert response.status_code == 200

    response = await http.post(
        "/api/v1/conversations",
        headers=headers,
        json={"focus_type": "scene", "focus_id": discovery_id},
    )
    assert response.status_code == 201
    conversation_id = response.json()["id"]

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "scene-message", "text": "I sat under the tree."},
    )
    assert response.status_code == 200, response.text
    assert "Scene focus" in talk_agent.calls[-1]["focus_context"]


@pytest.mark.asyncio
async def test_create_conversation_requires_owned_focus(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    _, first_headers, word_id = await create_word(http, sender, "focus-owner@example.com")
    second = await request_and_verify(http, sender, "focus-other@example.com")
    second_headers = bearer(second["session_token"])

    response = await http.post(
        "/api/v1/conversations",
        headers=second_headers,
        json={"focus_type": "word", "focus_id": word_id},
    )
    assert response.status_code == 404
    assert response.json()["code"] == "focus_not_found"


@pytest.mark.asyncio
async def test_talk_rate_limit(tmp_path) -> None:
    discovery_agent = FakeDiscoveryAgent()
    talk_agent = FakeTalkAgent()
    tts = FakeTTSProvider()
    async with talk_client(
        discovery_agent,
        talk_agent,
        tts,
        str(tmp_path),
        talk_limit=1,
    ) as (http, sender, _):
        _, headers, word_id = await create_word(http, sender, "rate-talk@example.com")
        conversation_id = await create_conversation(http, headers, word_id)

        first = await post_turn(
            http,
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers,
            json={"client_message_id": "rate-1", "text": "Hello."},
        )
        assert first.status_code == 200

        second = await post_turn(
            http,
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers,
            json={"client_message_id": "rate-2", "text": "Hello again."},
        )
        assert_problem(second, 429, "rate_limited", retry_after=True)


@pytest.mark.asyncio
async def test_p0_end_to_end_journey(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "journey@example.com")
    headers = bearer(verified["session_token"])
    assert (await http.get("/health/live")).headers["X-Request-ID"]

    response = await http.patch(
        "/api/v1/soul",
        headers=headers,
        json={"native_language": "en"},
    )
    assert response.status_code == 200

    response = await http.post(
        "/api/v1/soul/items",
        headers=headers,
        json={"kind": "interest", "text": "gardening"},
    )
    assert response.status_code == 201
    soul_item_id = response.json()["id"]

    response = await http.patch(
        f"/api/v1/soul/items/{soul_item_id}",
        headers=headers,
        json={"text": "growing herbs"},
    )
    assert response.status_code == 200
    assert response.json()["text"] == "growing herbs"

    response = await post_discovery(
        http,
        "/api/v1/discoveries",
        headers=headers,
        data={"text": "树"},
    )
    assert response.status_code == 200
    word_id = response.json()["word_id"]
    assert response.json()["audio"]["us"]["status"] == "unavailable"

    response = await http.post(
        "/api/v1/conversations",
        headers=headers,
        json={"focus_type": "word", "focus_id": word_id},
    )
    assert response.status_code == 201
    conversation_id = response.json()["id"]

    message_payload = {
        "client_message_id": "journey-1",
        "text": "I like this tree.",
    }
    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json=message_payload,
    )
    assert response.status_code == 200
    first_turn = response.json()
    assert first_turn["assistant_message"]["audio"]["status"] == "ready"

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json=message_payload,
    )
    assert response.status_code == 200
    retried_turn = response.json()
    assert retried_turn["user_message"]["id"] == first_turn["user_message"]["id"]
    assert retried_turn["assistant_message"]["id"] == first_turn["assistant_message"]["id"]

    response = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
    )
    assert response.status_code == 200
    assert len(response.json()["messages"]) == 2

    response = await http.delete("/api/v1/me", headers=headers)
    assert response.status_code == 202

    response = await http.get("/api/v1/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["content-type"].startswith("application/problem+json")
    assert response.json()["code"] == "unauthorized"


@pytest.mark.asyncio
async def test_stt_not_configured_returns_problem_json(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "stt-contract@example.com")
    headers = bearer(verified["session_token"])
    app.dependency_overrides[get_transcription_provider] = lambda: (
        NotConfiguredTranscriptionProvider()
    )

    response = await http.post(
        "/api/v1/audio/transcribe",
        headers=headers,
        files={"file": ("voice.wav", _wav_bytes(), "audio/wav")},
    )
    assert_problem(response, 503, "stt_not_configured")


@pytest.mark.asyncio
async def test_talk_logs_do_not_contain_message_text(talk_env, caplog) -> None:
    http, sender, _, _, _, _ = talk_env
    caplog.set_level(logging.INFO)
    _, headers, word_id = await create_word(http, sender, "logs-talk@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    text = "A very private sentence about a tree."

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "logs-1", "text": text},
    )
    assert response.status_code == 200

    token = headers["Authorization"].removeprefix("Bearer ")
    assert text not in caplog.text
    assert token not in caplog.text


@pytest.mark.asyncio
async def test_help_me_say_it_does_not_create_message(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "help@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    response = await http.post(
        f"/api/v1/conversations/{conversation_id}/help",
        headers=headers,
        json={"text": "我想说这棵树很漂亮。"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["natural_english"].startswith("I want to say")
    assert body["note"]
    assert body["alternatives"]
    assert body["audio"]["status"] == "ready"

    detail = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
    )
    assert detail.status_code == 200
    assert detail.json()["messages"] == []


@pytest.mark.asyncio
async def test_talk_persists_and_deduplicates_memories(talk_env) -> None:
    http, sender, sessions, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "memory@example.com")
    headers = bearer(verified["session_token"])
    account_id = verified["account"]["id"]
    _, _, word_id = await create_word(http, sender, "memory@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    agent.response.memories = [
        MemoryCandidate(
            kind="experience",
            text="The learner grows mint on their balcony.",
            confidence=0.9,
            importance=0.8,
        )
    ]

    first = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "memory-1", "text": "I grow mint on my balcony."},
    )
    assert first.status_code == 200, first.text
    second = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "memory-2", "text": "I water it every morning."},
    )
    assert second.status_code == 200, second.text

    async with sessions() as session:
        rows = list(
            await session.scalars(select(MemoryItem).where(MemoryItem.account_id == account_id))
        )

    experience = [row for row in rows if row.kind == "experience"]
    assert len(experience) == 1
    assert experience[0].mention_count == 2
    assert experience[0].source_id == second.json()["user_message"]["id"]
    assert experience[0].source_type == "conversation_message"
    assert experience[0].text == "The learner grows mint on their balcony."
    assert any(row.kind == "learning_error" for row in rows)


@pytest.mark.asyncio
async def test_memory_context_crosses_conversations_and_accounts(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "memory-recall@example.com")
    headers = bearer(verified["session_token"])
    _, _, word_id = await create_word(http, sender, "memory-recall@example.com")
    agent.response.memories = [
        MemoryCandidate(
            kind="experience",
            text="The learner keeps a small herb garden.",
            confidence=0.9,
            importance=0.8,
        )
    ]

    first_id = await create_conversation(http, headers, word_id)
    first = await post_turn(
        http,
        f"/api/v1/conversations/{first_id}/messages",
        headers=headers,
        json={"client_message_id": "recall-1", "text": "I keep herbs."},
    )
    assert first.status_code == 200, first.text

    second_id = await create_conversation(http, headers, word_id)
    second = await post_turn(
        http,
        f"/api/v1/conversations/{second_id}/messages",
        headers=headers,
        json={"client_message_id": "recall-2", "text": "What should I notice about this tree?"},
    )
    assert second.status_code == 200, second.text
    assert "herb garden" in agent.calls[-1]["learner_context"]

    other = await request_and_verify(http, sender, "memory-other@example.com")
    other_headers = bearer(other["session_token"])
    _, _, other_word_id = await create_word(http, sender, "memory-other@example.com")
    other_id = await create_conversation(http, other_headers, other_word_id)
    response = await post_turn(
        http,
        f"/api/v1/conversations/{other_id}/messages",
        headers=other_headers,
        json={"client_message_id": "recall-other", "text": "I like this tree."},
    )
    assert response.status_code == 200, response.text
    assert "herb garden" not in agent.calls[-1]["learner_context"]


@pytest.mark.asyncio
async def test_deleted_memory_is_excluded_from_context(talk_env) -> None:
    http, sender, sessions, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "memory-delete@example.com")
    headers = bearer(verified["session_token"])
    account_id = verified["account"]["id"]
    _, _, word_id = await create_word(http, sender, "memory-delete@example.com")
    agent.response.memories = [
        MemoryCandidate(
            kind="experience",
            text="The learner keeps a small herb garden.",
            confidence=0.9,
            importance=0.8,
        )
    ]

    conversation_id = await create_conversation(http, headers, word_id)
    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "deleted-memory-1", "text": "I keep herbs."},
    )
    assert response.status_code == 200, response.text

    async with sessions() as session:
        memory = await session.scalar(
            select(MemoryItem).where(
                MemoryItem.account_id == account_id,
                MemoryItem.kind == "experience",
            )
        )
        assert memory is not None
        memory.deleted_at = utcnow()
        await session.commit()

    next_id = await create_conversation(http, headers, word_id)
    response = await post_turn(
        http,
        f"/api/v1/conversations/{next_id}/messages",
        headers=headers,
        json={"client_message_id": "deleted-memory-2", "text": "What next?"},
    )
    assert response.status_code == 200, response.text
    assert "herb garden" not in agent.calls[-1]["learner_context"]


@pytest.mark.asyncio
async def test_help_uses_memory_context(tmp_path) -> None:
    discovery_agent = FakeDiscoveryAgent()
    talk_agent = FakeTalkAgent()
    help_agent = FakeHelpAgent()
    tts = FakeTTSProvider()
    async with talk_client(
        discovery_agent,
        talk_agent,
        tts,
        str(tmp_path),
        help_agent=help_agent,
    ) as (http, sender, _):
        verified = await request_and_verify(http, sender, "help-memory@example.com")
        headers = bearer(verified["session_token"])
        _, _, word_id = await create_word(http, sender, "help-memory@example.com")
        talk_agent.response.memories = [
            MemoryCandidate(
                kind="experience",
                text="The learner grows mint on their balcony.",
                confidence=0.9,
                importance=0.8,
            )
        ]
        conversation_id = await create_conversation(http, headers, word_id)
        response = await post_turn(
            http,
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers,
            json={"client_message_id": "help-memory-1", "text": "I grow mint."},
        )
        assert response.status_code == 200, response.text

        response = await http.post(
            f"/api/v1/conversations/{conversation_id}/help",
            headers=headers,
            json={"text": "我想说这棵树很漂亮。"},
        )
        assert response.status_code == 200, response.text
        assert "mint" in help_agent.calls[-1]["learner_context"]


@pytest.mark.asyncio
async def test_expired_memory_is_excluded_from_context(talk_env) -> None:
    http, sender, sessions, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "memory-expire@example.com")
    headers = bearer(verified["session_token"])
    account_id = verified["account"]["id"]
    _, _, word_id = await create_word(http, sender, "memory-expire@example.com")
    agent.response.memories = [
        MemoryCandidate(
            kind="experience",
            text="The learner visits a lake every summer.",
            confidence=0.9,
            importance=0.8,
        )
    ]

    conversation_id = await create_conversation(http, headers, word_id)
    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "expired-memory-1", "text": "I visit a lake."},
    )
    assert response.status_code == 200, response.text

    async with sessions() as session:
        memory = await session.scalar(
            select(MemoryItem).where(
                MemoryItem.account_id == account_id,
                MemoryItem.kind == "experience",
            )
        )
        assert memory is not None
        memory.expires_at = utcnow() - timedelta(days=1)
        await session.commit()

    next_id = await create_conversation(http, headers, word_id)
    response = await post_turn(
        http,
        f"/api/v1/conversations/{next_id}/messages",
        headers=headers,
        json={"client_message_id": "expired-memory-2", "text": "What next?"},
    )
    assert response.status_code == 200, response.text
    assert "lake every summer" not in agent.calls[-1]["learner_context"]


@pytest.mark.asyncio
async def test_grammar_annotation_is_persisted(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "grammar@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    agent.response.annotations = [
        Annotation(
            text="pour",
            kind="grammar",
            meaning_zh="pour + 液体 + from + 容器：从容器里倒出液体",
        )
    ]

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "grammar-1", "text": "I pour water."},
    )
    assert response.status_code == 200, response.text

    detail = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
    )
    annotations = detail.json()["messages"][1]["annotations"]
    assert annotations[0]["kind"] == "grammar"
    assert annotations[0]["text"] == "pour"


@pytest.mark.asyncio
async def test_save_talk_annotation_to_words(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "saved-word@example.com")
    headers = bearer(verified["session_token"])

    response = await http.post(
        "/api/v1/words/from-talk",
        headers=headers,
        json={
            "label": "plain",
            "meaning_zh": "不加其他东西地；直接地",
            "part_of_speech": "adv.",
            "example_en": "Drink it plain.",
        },
    )
    assert response.status_code == 201, response.text
    word_id = response.json()["word_id"]

    response = await http.get("/api/v1/words", headers=headers)
    assert response.status_code == 200, response.text
    words = response.json()["words"]
    assert any(word["id"] == word_id and word["label_en"] == "plain" for word in words)

    response = await http.get(f"/api/v1/words/{word_id}", headers=headers)
    assert response.status_code == 200, response.text
    content = response.json()["content"]
    assert content["pos"] == ["adv."]
    assert content["senses"][0]["example_en"] == "Drink it plain."


@pytest.mark.asyncio
async def test_pronunciation_audio_returns_us_and_uk(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "pronunciation@example.com")
    headers = bearer(verified["session_token"])

    response = await http.post(
        "/api/v1/audio/pronunciation",
        headers=headers,
        json={"text": "plain"},
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["us"]["status"] == "ready"
    assert body["uk"]["status"] == "ready"
    assert body["us"]["url"]

    audio = await http.get(body["us"]["url"], headers=headers)
    assert audio.status_code == 200
    assert audio.content


@pytest.mark.asyncio
async def test_recurring_errors_are_profiled_and_injected(talk_env) -> None:
    http, sender, sessions, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "error-profile@example.com")
    headers = bearer(verified["session_token"])
    account_id = verified["account"]["id"]
    _, _, word_id = await create_word(http, sender, "error-profile@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    agent.response.corrections = [
        Correction(
            original="She go to school.",
            suggestion="She goes to school.",
            note="第三人称单数要加 -s。",
            category="grammar",
            pattern="third_person_s",
        )
    ]

    first = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "error-profile-1", "text": "She go to school."},
    )
    assert first.status_code == 200, first.text

    second = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "error-profile-2", "text": "She go home."},
    )
    assert second.status_code == 200, second.text
    assert "third-person singular -s" in agent.calls[-1]["learner_context"]

    async with sessions() as session:
        pattern = await session.scalar(
            select(ErrorPattern).where(
                ErrorPattern.account_id == account_id,
                ErrorPattern.pattern_key == "third_person_s",
            )
        )
        assert pattern is not None
        assert pattern.occurrence_count == 2


@pytest.mark.asyncio
async def test_expression_annotation_can_include_ipa(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "expression-ipa@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    agent.response.annotations = [
        Annotation(
            text="help it dry",
            kind="expression",
            meaning_zh="帮助它变干；让它快点干",
            ipa="/help ɪt draɪ/",
            syllables="help it dry",
            vowels=["/e/", "/ɪ/", "/aɪ/"],
            consonants=["/h/", "/l/", "/p/", "/t/", "/d/", "/r/"],
            phonics="help 的 h 要送气；it 和 dry 连读",
        )
    ]

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "expression-ipa-1", "text": "Open the window."},
    )
    assert response.status_code == 200, response.text

    detail = await http.get(
        f"/api/v1/conversations/{conversation_id}",
        headers=headers,
    )
    annotation = detail.json()["messages"][1]["annotations"][0]
    assert annotation["kind"] == "expression"
    assert annotation["ipa"] == "/help ɪt draɪ/"
    assert annotation["vowels"] == ["/e/", "/ɪ/", "/aɪ/"]


def _wav_bytes() -> bytes:
    output = io.BytesIO()
    with wave.open(output, "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(16000)
        wav.writeframes(b"\x00\x00" * 1600)
    return output.getvalue()


@pytest.mark.asyncio
async def test_audio_transcription(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "stt@example.com")
    headers = bearer(verified["session_token"])

    response = await http.post(
        "/api/v1/audio/transcribe",
        headers=headers,
        files={"file": ("voice.wav", _wav_bytes(), "audio/wav")},
    )
    assert response.status_code == 200, response.text
    assert response.json()["text"] == "I saw a tree."


@pytest.mark.asyncio
async def test_audio_transcription_without_speech(talk_env) -> None:
    http, sender, _, _, _, _ = talk_env
    verified = await request_and_verify(http, sender, "stt-empty@example.com")
    headers = bearer(verified["session_token"])
    app.dependency_overrides[get_transcription_provider] = lambda: NoSpeechTranscriptionProvider()

    response = await http.post(
        "/api/v1/audio/transcribe",
        headers=headers,
        files={"file": ("voice.wav", _wav_bytes(), "audio/wav")},
    )
    assert response.status_code == 422
    assert response.json()["code"] == "no_speech"


@pytest.mark.asyncio
async def test_experience_extraction_and_history(talk_env) -> None:
    http, sender, sessions, _, _, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "experience@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "experience-1", "text": "I saw a tree today."},
    )
    assert response.status_code == 200

    async with sessions() as session:
        job = await session.scalar(
            select(ExperienceJob).where(ExperienceJob.conversation_id == conversation_id)
        )
        assert job is not None
        assert job.status == "pending"
        settings = app.dependency_overrides[get_settings]()
        agent = FakeExperienceAgent()
        assert await process_due_experience_jobs(session, agent, settings) == 1

    response = await http.get("/api/v1/history", headers=headers)
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    assert len(items) == 2
    assert {item["kind"] for item in items} == {"life", "learning"}
    assert all(item["conversation_id"] == conversation_id for item in items)
    assert all(item["focus_title"] == "tree" for item in items)
    assert all(item["summary"] for item in items)

    life_id = next(item["id"] for item in items if item["kind"] == "life")
    response = await http.get(f"/api/v1/experiences/{life_id}", headers=headers)
    assert response.status_code == 200
    detail = response.json()
    assert detail["kind"] == "life"
    assert any(source["source_type"] == "message" for source in detail["sources"])
    assert any(source["source_type"] == "word" for source in detail["sources"])
    assert any(source["source_type"] == "expression" for source in detail["sources"])

    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={
            "client_message_id": "experience-2",
            "text": "We stayed under the tree for an hour.",
        },
    )
    assert response.status_code == 200
    async with sessions() as session:
        settings = app.dependency_overrides[get_settings]()
        agent = FakeExperienceAgent()
        agent.extraction.life.summary = "和女儿在公园的树荫下休息了一个小时。"
        assert await process_due_experience_jobs(session, agent, settings) == 1

    response = await http.get("/api/v1/history", headers=headers)
    assert response.status_code == 200
    updated_items = response.json()["items"]
    assert len(updated_items) == 2
    updated_life = next(item for item in updated_items if item["kind"] == "life")
    assert updated_life["id"] == life_id
    assert updated_life["summary"] == "和女儿在公园的树荫下休息了一个小时。"

    other = await request_and_verify(http, sender, "experience-other@example.com")
    other_headers = bearer(other["session_token"])
    other_history = await http.get("/api/v1/history", headers=other_headers)
    assert other_history.status_code == 200
    assert other_history.json()["items"] == []
    other_detail = await http.get(
        f"/api/v1/experiences/{life_id}",
        headers=other_headers,
    )
    assert_problem(other_detail, 404, "experience_not_found")


@pytest.mark.asyncio
async def test_experience_rejects_invalid_evidence(talk_env) -> None:
    http, sender, sessions, _, _, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "experience-invalid@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "invalid-1", "text": "I saw a tree today."},
    )

    async with sessions() as session:
        settings = app.dependency_overrides[get_settings]()
        agent = FakeExperienceAgent()
        agent.extraction.life.evidence_sequences = [999]
        agent.extraction.learning = None
        await process_due_experience_jobs(session, agent, settings)

    response = await http.get("/api/v1/history", headers=headers)
    assert response.status_code == 200
    assert response.json()["items"] == []


@pytest.mark.asyncio
async def test_experience_job_retries_then_fails(talk_env) -> None:
    http, sender, sessions, _, _, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "experience-retry@example.com")
    conversation_id = await create_conversation(http, headers, word_id)
    await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "retry-1", "text": "I saw a tree today."},
    )

    settings = app.dependency_overrides[get_settings]()
    agent = FakeExperienceAgent()
    agent.fail = True
    async with sessions() as session:
        base = utcnow()
        assert await process_due_experience_jobs(session, agent, settings, now=base) == 0
        assert (
            await process_due_experience_jobs(
                session, agent, settings, now=base + timedelta(hours=1)
            )
            == 0
        )
        assert (
            await process_due_experience_jobs(
                session, agent, settings, now=base + timedelta(hours=2)
            )
            == 0
        )
        job = await session.scalar(
            select(ExperienceJob).where(ExperienceJob.conversation_id == conversation_id)
        )
        assert job is not None
        assert job.status == "failed"
        assert job.attempts == 3


@pytest.mark.asyncio
async def test_talk_and_help_receive_relevant_experience_context(tmp_path) -> None:
    discovery_agent = FakeDiscoveryAgent()
    talk_agent = FakeTalkAgent()
    help_agent = FakeHelpAgent()
    tts = FakeTTSProvider()
    async with talk_client(
        discovery_agent,
        talk_agent,
        tts,
        str(tmp_path),
        help_agent=help_agent,
    ) as (http, sender, sessions):
        verified = await request_and_verify(http, sender, "experience-context@example.com")
        headers = bearer(verified["session_token"])
        account_id = verified["account"]["id"]
        _, _, word_id = await create_word(http, sender, "experience-context@example.com")
        conversation_id = await create_conversation(http, headers, word_id)

        other = await request_and_verify(http, sender, "experience-other-context@example.com")
        other_account_id = other["account"]["id"]
        async with sessions() as session:
            experience = Experience(
                account_id=account_id,
                conversation_id=conversation_id,
                kind="life",
                summary="和女儿在公园的树荫下休息。",
                confidence=0.9,
            )
            session.add(experience)
            await session.flush()
            session.add(
                ExperienceSource(
                    experience_id=experience.id,
                    source_type="expression",
                    source_id="tree",
                )
            )
            session.add(
                Experience(
                    account_id=account_id,
                    conversation_id=conversation_id,
                    kind="learning",
                    summary="这是一次低置信度的学习记录。",
                    confidence=0.1,
                )
            )
            other_conversation = Conversation(
                account_id=other_account_id,
                focus_type="word",
                focus_id=word_id,
                status="active",
            )
            session.add(other_conversation)
            await session.flush()
            session.add(
                Experience(
                    account_id=other_account_id,
                    conversation_id=other_conversation.id,
                    kind="life",
                    summary="另一个账号的 tree 经历。",
                    confidence=0.9,
                )
            )
            await session.commit()

        response = await post_turn(
            http,
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers,
            json={"client_message_id": "experience-context-1", "text": "I saw a tree."},
        )
        assert response.status_code == 200, response.text
        context = talk_agent.calls[-1]["learner_context"]
        assert "life" in context
        assert "低置信度" not in context
        assert "另一个账号" not in context

        response = await http.post(
            f"/api/v1/conversations/{conversation_id}/help",
            headers=headers,
            json={"text": "我想说这棵树。"},
        )
        assert response.status_code == 200, response.text
        assert "life" in help_agent.calls[-1]["learner_context"]
        assert "低置信度" not in help_agent.calls[-1]["learner_context"]


@pytest.mark.asyncio
async def test_experience_context_failure_does_not_block_talk(talk_env, monkeypatch) -> None:
    http, sender, _, _, agent, _ = talk_env
    _, headers, word_id = await create_word(http, sender, "experience-fail@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    async def fail(*args, **kwargs):
        raise RuntimeError("context unavailable")

    monkeypatch.setattr("learner.context.get_experience_context", fail)
    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "experience-fail-1", "text": "I saw a tree."},
    )
    assert response.status_code == 200, response.text
    assert "life" not in agent.calls[-1]["learner_context"]


@pytest.mark.asyncio
async def test_replacing_memory_supersedes_the_old_fact(talk_env) -> None:
    http, sender, sessions, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "memory-supersede@example.com")
    headers = bearer(verified["session_token"])
    account_id = verified["account"]["id"]
    _, _, word_id = await create_word(http, sender, "memory-supersede@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    agent.response.memories = [
        MemoryCandidate(
            kind="preference",
            text="The learner loves coffee.",
            confidence=0.9,
        )
    ]
    first = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "supersede-1", "text": "I love coffee."},
    )
    assert first.status_code == 200, first.text

    agent.response.memories = [
        MemoryCandidate(
            kind="preference",
            text="The learner no longer drinks coffee.",
            confidence=0.95,
            relation="replaces",
            replaces_text="The learner loves coffee.",
        )
    ]
    second = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "supersede-2", "text": "I stopped drinking coffee."},
    )
    assert second.status_code == 200, second.text

    async with sessions() as session:
        rows = list(
            await session.scalars(
                select(MemoryItem).where(
                    MemoryItem.account_id == account_id,
                    MemoryItem.kind == "preference",
                )
            )
        )

    active = [row for row in rows if row.status == "active"]
    superseded = [row for row in rows if row.status == "superseded"]
    assert len(active) == 1
    assert active[0].text == "The learner no longer drinks coffee."
    assert len(superseded) == 1
    assert superseded[0].text == "The learner loves coffee."
    assert superseded[0].superseded_by == active[0].id
    assert superseded[0].valid_until is not None

    third = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "supersede-3", "text": "What should I drink?"},
    )
    assert third.status_code == 200, third.text
    context = agent.calls[-1]["learner_context"]
    assert "no longer drinks coffee" in context
    assert "loves coffee" not in context


@pytest.mark.asyncio
async def test_conflicting_memory_is_not_injected(talk_env) -> None:
    http, sender, sessions, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "memory-conflict@example.com")
    headers = bearer(verified["session_token"])
    account_id = verified["account"]["id"]
    _, _, word_id = await create_word(http, sender, "memory-conflict@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    agent.response.memories = [
        MemoryCandidate(
            kind="preference",
            text="The learner is a night owl.",
            confidence=0.95,
            relation="contradicts",
        )
    ]
    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "conflict-1", "text": "Maybe I am a night owl."},
    )
    assert response.status_code == 200, response.text

    async with sessions() as session:
        row = await session.scalar(
            select(MemoryItem).where(
                MemoryItem.account_id == account_id,
                MemoryItem.text == "The learner is a night owl.",
            )
        )
    assert row is not None
    assert row.status == "conflicted"

    next_response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "conflict-2", "text": "Tell me about mornings."},
    )
    assert next_response.status_code == 200, next_response.text
    assert "night owl" not in agent.calls[-1]["learner_context"]


@pytest.mark.asyncio
async def test_boundary_filters_related_learner_context(talk_env) -> None:
    http, sender, sessions, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "memory-boundary@example.com")
    headers = bearer(verified["session_token"])
    account_id = verified["account"]["id"]
    _, _, word_id = await create_word(http, sender, "memory-boundary@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    agent.response.memories = [
        MemoryCandidate(kind="preference", text="The learner loves coffee.", confidence=0.9)
    ]
    first = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "boundary-1", "text": "I love coffee."},
    )
    assert first.status_code == 200, first.text

    agent.response.memories = [
        MemoryCandidate(
            kind="do_not_mention",
            text="coffee",
            confidence=1.0,
            importance=1.0,
        )
    ]
    second = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "boundary-2", "text": "Don't mention coffee again."},
    )
    assert second.status_code == 200, second.text

    async with sessions() as session:
        boundary = await session.scalar(
            select(MemoryItem).where(
                MemoryItem.account_id == account_id,
                MemoryItem.kind == "do_not_mention",
            )
        )
    assert boundary is not None

    third = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "boundary-3", "text": "What should I drink?"},
    )
    assert third.status_code == 200, third.text
    assert "coffee" not in agent.calls[-1]["learner_context"].lower()


@pytest.mark.asyncio
async def test_auto_extract_off_skips_new_memories_but_keeps_corrections(talk_env) -> None:
    http, sender, sessions, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "memory-auto-off@example.com")
    headers = bearer(verified["session_token"])
    account_id = verified["account"]["id"]
    _, _, word_id = await create_word(http, sender, "memory-auto-off@example.com")
    conversation_id = await create_conversation(http, headers, word_id)

    patched = await http.patch("/api/v1/soul", headers=headers, json={"auto_extract": False})
    assert patched.status_code == 200, patched.text

    agent.response.memories = [
        MemoryCandidate(kind="preference", text="The learner loves jazz.", confidence=0.9)
    ]
    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "auto-off-1", "text": "I am grow mint."},
    )
    assert response.status_code == 200, response.text

    async with sessions() as session:
        rows = list(
            await session.scalars(select(MemoryItem).where(MemoryItem.account_id == account_id))
        )
    assert all("jazz" not in row.text for row in rows)
    assert any(row.kind == "learning_error" for row in rows)


@pytest.mark.asyncio
async def test_talk_context_includes_word_encounters(talk_env) -> None:
    http, sender, _, _, agent, _ = talk_env
    verified = await request_and_verify(http, sender, "word-memory@example.com")
    headers = bearer(verified["session_token"])

    for index in range(2):
        discovered = await post_discovery(
            http,
            "/api/v1/discoveries",
            headers=headers,
            data={"text": "树", "context": f"garden {index}"},
        )
        assert discovered.status_code == 200, discovered.text
    word_id = discovered.json()["word_id"]

    conversation_id = await create_conversation(http, headers, word_id)
    response = await post_turn(
        http,
        f"/api/v1/conversations/{conversation_id}/messages",
        headers=headers,
        json={"client_message_id": "word-memory-1", "text": "Look at this tree."},
    )
    assert response.status_code == 200, response.text

    context = agent.calls[-1]["learner_context"]
    assert "word: tree" in context
    assert "seen 2 time(s)" in context
