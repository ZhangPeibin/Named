import asyncio
from pathlib import Path as FilePath

import pytest
from sqlalchemy import select
from test_discovery import FakeTTSProvider
from test_talk import (
    FakeDiscoveryAgent,
    FakeTalkAgent,
    create_conversation,
    create_word,
    post_turn,
    talk_client,
)

from config import get_settings
from jobs.queue import process_due_jobs
from main import app
from media import LocalMediaStore
from models import AgentJob
from talk.audio import synthesize_message_audio
from tts.service import SpeechAudioService


@pytest.mark.asyncio
async def test_talk_message_audio_is_synthesized_in_background(tmp_path) -> None:
    discovery_agent = FakeDiscoveryAgent()
    talk_agent = FakeTalkAgent()
    tts = FakeTTSProvider()

    async with talk_client(
        discovery_agent,
        talk_agent,
        tts,
        str(tmp_path),
    ) as (http, sender, sessions):
        settings = app.dependency_overrides[get_settings]()
        settings.talk_async_audio_enabled = True

        _, headers, word_id = await create_word(http, sender, "async-audio@example.com")
        conversation_id = await create_conversation(http, headers, word_id)

        response = await post_turn(
            http,
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers,
            json={
                "client_message_id": "async-audio-1",
                "text": "I am grow mint on my balcony.",
            },
        )
        assert response.status_code == 200, response.text
        assistant = response.json()["assistant_message"]
        assert assistant["audio"]["status"] == "pending"

        async with sessions() as session:
            jobs = list(await session.scalars(select(AgentJob)))
            assert len(jobs) == 1
            assert jobs[0].type == "tts.synthesize"

        speech_service = SpeechAudioService(
            settings,
            tts,
            LocalMediaStore(FilePath(tmp_path)),
        )

        async def handle_tts(job: AgentJob) -> None:
            await synthesize_message_audio(
                job.payload_json["message_id"],
                job.payload_json["text"],
                speech_service=speech_service,
                session_factory=sessions,
            )

        async with sessions() as session:
            assert await process_due_jobs(session, {"tts.synthesize": handle_tts}) == 1

        audio = None
        for _ in range(20):
            audio = await http.get(
                f"/api/v1/conversations/{conversation_id}/messages/{assistant['id']}/audio",
                headers=headers,
            )
            assert audio.status_code == 200, audio.text
            if audio.json()["status"] == "ready":
                break
            await asyncio.sleep(0.05)

        assert audio is not None
        assert audio.json()["status"] == "ready"
        assert audio.json()["url"]


@pytest.mark.asyncio
async def test_talk_message_audio_stays_synchronous_by_default(tmp_path) -> None:
    discovery_agent = FakeDiscoveryAgent()
    talk_agent = FakeTalkAgent()
    tts = FakeTTSProvider()

    async with talk_client(
        discovery_agent,
        talk_agent,
        tts,
        str(tmp_path),
    ) as (http, sender, _sessions):
        _, headers, word_id = await create_word(http, sender, "sync-audio@example.com")
        conversation_id = await create_conversation(http, headers, word_id)

        response = await post_turn(
            http,
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers,
            json={
                "client_message_id": "sync-audio-1",
                "text": "I am grow mint on my balcony.",
            },
        )
        assert response.status_code == 200, response.text
        assert response.json()["assistant_message"]["audio"]["status"] == "ready"
