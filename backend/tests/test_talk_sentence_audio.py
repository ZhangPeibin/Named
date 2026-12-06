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
from models import AgentJob, MessageAudioChunk
from talk.audio import split_sentences
from tts.service import SpeechAudioService


def test_split_sentences_handles_english_and_chinese() -> None:
    assert split_sentences("Hello there. How are you? I am fine.") == [
        "Hello there.",
        "How are you?",
        "I am fine.",
    ]
    assert split_sentences("你好。今天好吗？") == ["你好。", "今天好吗？"]
    assert split_sentences("No punctuation here") == ["No punctuation here"]


@pytest.mark.asyncio
async def test_talk_sentence_audio_creates_chunks_and_playlist(tmp_path) -> None:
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
        settings.talk_sentence_audio_enabled = True

        _, headers, word_id = await create_word(http, sender, "sentence-audio@example.com")
        conversation_id = await create_conversation(http, headers, word_id)

        response = await post_turn(
            http,
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers,
            json={
                "client_message_id": "sentence-audio-1",
                "text": "I am grow mint on my balcony.",
            },
        )
        assert response.status_code == 200, response.text
        assistant = response.json()["assistant_message"]

        async with sessions() as session:
            chunks = list(
                await session.scalars(
                    select(MessageAudioChunk)
                    .where(MessageAudioChunk.message_id == assistant["id"])
                    .order_by(MessageAudioChunk.sequence)
                )
            )
            assert len(chunks) >= 2
            assert " ".join(chunk.text for chunk in chunks) == talk_agent.response.reply
            assert all(chunk.status == "pending" for chunk in chunks)

            jobs = list(await session.scalars(select(AgentJob)))
            assert len([job for job in jobs if job.type == "tts.sentence"]) == len(chunks)

        speech_service = SpeechAudioService(
            settings,
            tts,
            LocalMediaStore(FilePath(get_settings().media_root)),
        )

        async def handle_chunk(job: AgentJob) -> None:
            async with sessions() as session:
                chunk = await session.get(
                    MessageAudioChunk,
                    job.payload_json["chunk_id"],
                )
                assert chunk is not None
                if chunk.audio_key:
                    return
                _, key = await speech_service.synthesize(session, chunk.text)
                chunk.audio_key = key
                chunk.status = "ready" if key else "unavailable"
                await session.commit()

        async with sessions() as session:
            assert await process_due_jobs(
                session,
                {"tts.sentence": handle_chunk},
            ) == len(chunks)

        playlist = await http.get(
            f"/api/v1/conversations/{conversation_id}/messages/{assistant['id']}/audio/playlist",
            headers=headers,
        )
        assert playlist.status_code == 200, playlist.text
        payload = playlist.json()
        assert payload["message_id"] == assistant["id"]
        assert len(payload["chunks"]) == len(chunks)
        assert [chunk["sequence"] for chunk in payload["chunks"]] == list(range(len(chunks)))
        assert all(chunk["audio"]["status"] == "ready" for chunk in payload["chunks"])


@pytest.mark.asyncio
async def test_talk_audio_playlist_falls_back_to_full_audio(tmp_path) -> None:
    discovery_agent = FakeDiscoveryAgent()
    talk_agent = FakeTalkAgent()
    tts = FakeTTSProvider()

    async with talk_client(
        discovery_agent,
        talk_agent,
        tts,
        str(tmp_path),
    ) as (http, sender, _sessions):
        _, headers, word_id = await create_word(http, sender, "fallback-audio@example.com")
        conversation_id = await create_conversation(http, headers, word_id)

        response = await post_turn(
            http,
            f"/api/v1/conversations/{conversation_id}/messages",
            headers=headers,
            json={
                "client_message_id": "fallback-audio-1",
                "text": "I am grow mint on my balcony.",
            },
        )
        assert response.status_code == 200, response.text
        assistant = response.json()["assistant_message"]

        playlist = await http.get(
            f"/api/v1/conversations/{conversation_id}/messages/{assistant['id']}/audio/playlist",
            headers=headers,
        )
        assert playlist.status_code == 200, playlist.text
        chunks = playlist.json()["chunks"]
        assert len(chunks) == 1
        assert chunks[0]["sequence"] == 0
        assert chunks[0]["text"] == talk_agent.response.reply
        assert chunks[0]["audio"]["status"] == "ready"
