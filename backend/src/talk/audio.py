from __future__ import annotations

import logging

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from models import ConversationMessage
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
