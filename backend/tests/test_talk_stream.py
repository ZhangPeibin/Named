import pytest
from test_discovery import FakeTTSProvider
from test_talk import (
    FakeDiscoveryAgent,
    FakeTalkAgent,
    create_conversation,
    create_word,
    talk_client,
)

from main import app
from talk.agent import TalkStreamAgent, get_talk_stream_agent
from talk.schemas import TalkResponse


class FakeTalkStreamAgent(TalkStreamAgent):
    def __init__(self, response: TalkResponse) -> None:
        self.response = response
        self.calls: list[dict] = []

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
        self.calls.append({"user_text": user_text})
        for chunk in ("That ", "sounds ", "lovely."):
            await emit(chunk)
        return self.response


@pytest.mark.asyncio
async def test_talk_sse_streams_deltas_and_final(tmp_path) -> None:
    discovery_agent = FakeDiscoveryAgent()
    talk_agent = FakeTalkAgent()
    tts = FakeTTSProvider()
    stream_agent = FakeTalkStreamAgent(talk_agent.response)

    async with talk_client(
        discovery_agent,
        talk_agent,
        tts,
        str(tmp_path),
    ) as (http, sender, _sessions):
        app.dependency_overrides[get_talk_stream_agent] = lambda: stream_agent

        _, headers, word_id = await create_word(http, sender, "stream@example.com")
        conversation_id = await create_conversation(http, headers, word_id)

        body = ""
        async with http.stream(
            "POST",
            f"/api/v1/conversations/{conversation_id}/messages/stream",
            headers=headers,
            json={
                "client_message_id": "stream-1",
                "text": "I am grow mint on my balcony.",
            },
        ) as response:
            assert response.status_code == 200, response.text
            async for chunk in response.aiter_text():
                body += chunk

        assert "event: delta" in body
        assert "That " in body
        assert "event: final" in body
        assert "event: done" in body

        conversation = await http.get(
            f"/api/v1/conversations/{conversation_id}",
            headers=headers,
        )
        assert conversation.status_code == 200, conversation.text
        messages = conversation.json()["messages"]
        assert len(messages) == 2
        assert messages[1]["text"] == talk_agent.response.reply


@pytest.mark.asyncio
async def test_talk_sse_replays_existing_turn_idempotently(tmp_path) -> None:
    discovery_agent = FakeDiscoveryAgent()
    talk_agent = FakeTalkAgent()
    tts = FakeTTSProvider()
    stream_agent = FakeTalkStreamAgent(talk_agent.response)

    async with talk_client(
        discovery_agent,
        talk_agent,
        tts,
        str(tmp_path),
    ) as (http, sender, _sessions):
        app.dependency_overrides[get_talk_stream_agent] = lambda: stream_agent

        _, headers, word_id = await create_word(http, sender, "stream-idem@example.com")
        conversation_id = await create_conversation(http, headers, word_id)
        payload = {
            "client_message_id": "stream-idem-1",
            "text": "I am grow mint on my balcony.",
        }

        async with http.stream(
            "POST",
            f"/api/v1/conversations/{conversation_id}/messages/stream",
            headers=headers,
            json=payload,
        ) as response:
            assert response.status_code == 200
            async for _ in response.aiter_text():
                pass

        body = ""
        async with http.stream(
            "POST",
            f"/api/v1/conversations/{conversation_id}/messages/stream",
            headers=headers,
            json=payload,
        ) as response:
            assert response.status_code == 200
            async for chunk in response.aiter_text():
                body += chunk

        assert "event: delta" not in body
        assert "event: final" in body
        assert len(stream_agent.calls) == 1
