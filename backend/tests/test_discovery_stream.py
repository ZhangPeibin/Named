from types import SimpleNamespace

import pytest
from test_discovery import (
    FakeDiscoveryAgent,
    FakeTTSProvider,
    bearer,
    discovery_client,
    request_and_verify,
    word_output,
)

from discovery.agent import get_discovery_stream_agent
from main import app


class FakeDiscoveryStreamAgent:
    def __init__(self, output) -> None:
        self.output = output
        self.calls: list[tuple[str, str, str | None]] = []

    async def analyze_stream(
        self,
        text: str,
        native_language: str,
        *,
        context: str | None = None,
        emit,
    ):
        self.calls.append((text, native_language, context))
        await emit(
            SimpleNamespace(
                focus=self.output.focus,
                word=None,
                scene=None,
            )
        )
        await emit(self.output)
        return self.output


@pytest.mark.asyncio
async def test_discovery_sse_streams_focus_and_final(tmp_path) -> None:
    output = word_output("tree")
    agent = FakeDiscoveryAgent(output)
    tts = FakeTTSProvider()
    stream_agent = FakeDiscoveryStreamAgent(output)

    async with discovery_client(
        agent,
        tts,
        str(tmp_path),
    ) as (http, sender, _sessions, _agent, _tts, _card, _lookup):
        app.dependency_overrides[get_discovery_stream_agent] = lambda: stream_agent
        verified = await request_and_verify(http, sender, "discovery-stream@example.com")
        headers = bearer(verified["session_token"])

        body = ""
        async with http.stream(
            "POST",
            "/api/v1/discoveries/stream",
            headers=headers,
            data={"text": "树"},
        ) as response:
            assert response.status_code == 200, response.text
            async for chunk in response.aiter_text():
                body += chunk

        assert "event: meta" in body
        assert "event: focus" in body
        assert "event: word" in body
        assert "event: final" in body
        assert "event: done" in body
        assert stream_agent.calls[0][0] == "树"
