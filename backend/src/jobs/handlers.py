from __future__ import annotations

from config import get_settings
from database import SessionFactory
from media import get_media_store
from memory.ingest import extract_and_record_turn
from models import AgentJob
from talk.audio import synthesize_message_audio
from tts.provider import get_tts_provider
from tts.service import SpeechAudioService


async def handle_tts_synthesize(job: AgentJob) -> None:
    payload = job.payload_json
    message_id = payload.get("message_id")
    text = payload.get("text")
    if not isinstance(message_id, str) or not isinstance(text, str):
        raise ValueError("Invalid tts.synthesize payload.")
    speech_service = SpeechAudioService(
        get_settings(),
        get_tts_provider(),
        get_media_store(),
    )
    await synthesize_message_audio(
        message_id,
        text,
        speech_service=speech_service,
        session_factory=SessionFactory,
    )


async def handle_memory_extract(job: AgentJob) -> None:
    payload = job.payload_json
    text = payload.get("text")
    source_id = payload.get("source_id")
    source_type = payload.get("source_type", "conversation_message")
    if job.account_id is None or not isinstance(text, str) or not isinstance(source_id, str):
        raise ValueError("Invalid memory.extract payload.")
    await extract_and_record_turn(
        job.account_id,
        text,
        source_id,
        source_type=source_type,
        session_factory=SessionFactory,
    )


HANDLERS = {
    "tts.synthesize": handle_tts_synthesize,
    "memory.extract": handle_memory_extract,
}
