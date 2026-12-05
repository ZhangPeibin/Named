from __future__ import annotations

import logging
import re

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from models import ConversationMessage, MessageAudioChunk
from tts.service import SpeechAudioService

logger = logging.getLogger("named.talk.audio")


async def synthesize_message_audio(
    message_id: str,
    text: str,
    *,
    speech_service: SpeechAudioService,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    try:
        async with session_factory() as session:
            message = await session.get(ConversationMessage, message_id)
            if message is None or message.role != "assistant" or message.audio_key:
                return
            _, audio_key = await speech_service.synthesize(session, text)
            if audio_key is not None:
                message.audio_key = audio_key
            await session.commit()
            logger.info(
                "Talk audio %s message_id=%s",
                "ready" if audio_key else "unavailable",
                message_id,
            )
    except Exception:
        logger.warning("Talk audio background synthesis failed message_id=%s", message_id)


_SENTENCE_BOUNDARY = re.compile(r"([.!?](?=\s|$)|[。！？])")


def split_sentences(text: str, *, max_chunks: int = 20) -> list[str]:
    parts: list[str] = []
    start = 0
    for match in _SENTENCE_BOUNDARY.finditer(text):
        part = text[start : match.end()].strip()
        if part:
            parts.append(part)
        start = match.end()
    tail = text[start:].strip()
    if tail:
        parts.append(tail)
    if len(parts) > max_chunks:
        head = parts[: max_chunks - 1]
        merged = " ".join(parts[max_chunks - 1 :])
        parts = [*head, merged]
    return parts


async def create_message_audio_chunks(
    session: AsyncSession,
    message: ConversationMessage,
    text: str,
    *,
    max_chunks: int = 20,
) -> list[MessageAudioChunk]:
    existing = list(
        await session.scalars(
            select(MessageAudioChunk)
            .where(MessageAudioChunk.message_id == message.id)
            .order_by(MessageAudioChunk.sequence)
        )
    )
    if existing:
        return existing

    sentences = split_sentences(text, max_chunks=max_chunks)
    if not sentences:
        return []
    chunks = [
        MessageAudioChunk(
            message_id=message.id,
            sequence=index,
            text=sentence,
            status="pending",
        )
        for index, sentence in enumerate(sentences)
    ]
    session.add_all(chunks)
    await session.flush()
    return chunks
