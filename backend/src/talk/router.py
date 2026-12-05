from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.responses import StreamingResponse

from agents.rollout import require_stream_canary
from auth.router import CurrentAuthDep, SessionDep, SettingsDep
from errors import ApiError
from jobs.queue import enqueue_job
from ratelimit import TalkRateLimitDep
from sse import encode_sse
from talk.agent import (
    HelpAgent,
    OpenerAgent,
    TalkAgent,
    TalkStreamAgent,
    get_help_agent,
    get_opener_agent,
    get_talk_agent,
    get_talk_stream_agent,
)
from talk.schemas import (
    ConversationCreate,
    ConversationOut,
    ConversationUpdate,
    EndConversationOut,
    HelpRequest,
    HelpResponse,
    MessageAudioPlaylistOut,
    MessageCreate,
    MessageOut,
    TurnOut,
)
from talk.service import (
    create_conversation,
    end_conversation,
    get_conversation,
    get_message_audio,
    get_message_audio_playlist,
    help_expression,
    open_conversation,
    send_message,
    stream_turn,
    update_conversation,
)
from tts.deps import SpeechAudioServiceDep
from tts.schemas import SpeechAudioOut

router = APIRouter(prefix="/conversations", tags=["talk"])

TalkAgentDep = Annotated[TalkAgent, Depends(get_talk_agent)]
TalkStreamAgentDep = Annotated[TalkStreamAgent, Depends(get_talk_stream_agent)]
HelpAgentDep = Annotated[HelpAgent, Depends(get_help_agent)]
OpenerAgentDep = Annotated[OpenerAgent, Depends(get_opener_agent)]


@router.post("", response_model=ConversationOut, status_code=status.HTTP_201_CREATED)
async def create(
    payload: ConversationCreate,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
) -> ConversationOut:
    return await create_conversation(session, current.account.id, payload, settings)


@router.get("/{conversation_id}", response_model=ConversationOut)
async def read(
    conversation_id: str,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
) -> ConversationOut:
    return await get_conversation(session, current.account.id, conversation_id, settings)


@router.patch("/{conversation_id}", response_model=ConversationOut)
async def update(
    conversation_id: str,
    payload: ConversationUpdate,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
) -> ConversationOut:
    return await update_conversation(
        session,
        current.account.id,
        conversation_id,
        payload,
        settings,
    )


@router.post("/{conversation_id}/opener", response_model=MessageOut)
async def open(
    conversation_id: str,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    agent: OpenerAgentDep,
    speech_service: SpeechAudioServiceDep,
    _: TalkRateLimitDep,
) -> MessageOut:
    message = await open_conversation(
        session,
        current.account.id,
        conversation_id,
        agent,
        speech_service,
        settings,
    )
    if (
        settings.talk_async_audio_enabled
        and message.audio is not None
        and message.audio.status == "pending"
    ):
        await enqueue_job(
            session,
            "tts.synthesize",
            account_id=current.account.id,
            payload={"message_id": message.id, "text": message.text},
            idempotency_key=f"tts:{message.id}",
        )
        await session.commit()
    return message


@router.post("/{conversation_id}/messages", response_model=TurnOut)
async def post_message(
    conversation_id: str,
    payload: MessageCreate,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    agent: TalkAgentDep,
    speech_service: SpeechAudioServiceDep,
    _: TalkRateLimitDep,
) -> TurnOut:
    turn = await send_message(
        session,
        current.account.id,
        conversation_id,
        payload,
        agent,
        speech_service,
        settings,
    )
    queued = False
    if settings.memory_timeline_enabled:
        await enqueue_job(
            session,
            "memory.extract",
            account_id=current.account.id,
            payload={"text": payload.text, "source_id": turn.user_message.id},
            idempotency_key=f"memory:{turn.user_message.id}",
        )
        queued = True
    if (
        settings.talk_async_audio_enabled
        and turn.assistant_message.audio is not None
        and turn.assistant_message.audio.status == "pending"
    ):
        await enqueue_job(
            session,
            "tts.synthesize",
            account_id=current.account.id,
            payload={
                "message_id": turn.assistant_message.id,
                "text": turn.assistant_message.text,
            },
            idempotency_key=f"tts:{turn.assistant_message.id}",
        )
        queued = True
    if queued:
        await session.commit()
    return turn


@router.post("/{conversation_id}/messages/stream")
async def post_message_stream(
    conversation_id: str,
    payload: MessageCreate,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    agent: TalkStreamAgentDep,
    speech_service: SpeechAudioServiceDep,
    _: TalkRateLimitDep,
) -> StreamingResponse:
    require_stream_canary("talk.stream", current.account.id, settings)

    async def events():
        try:
            async for event, data in stream_turn(
                session,
                current.account.id,
                conversation_id,
                payload,
                agent,
                speech_service,
                settings,
            ):
                yield encode_sse(event, data)
        except ApiError as exc:
            yield encode_sse("error", {"code": exc.code, "message": exc.message})
        except Exception:
            yield encode_sse(
                "error",
                {
                    "code": "stream_failed",
                    "message": "The conversation stream failed.",
                },
            )

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/{conversation_id}/messages/{message_id}/audio", response_model=SpeechAudioOut)
async def message_audio(
    conversation_id: str,
    message_id: str,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    speech_service: SpeechAudioServiceDep,
) -> SpeechAudioOut:
    audio, text = await get_message_audio(
        session,
        current.account.id,
        conversation_id,
        message_id,
        speech_service,
        settings,
    )
    if audio.status == "pending":
        await enqueue_job(
            session,
            "tts.synthesize",
            account_id=current.account.id,
            payload={"message_id": message_id, "text": text},
            idempotency_key=f"tts:{message_id}",
        )
        await session.commit()
    return audio


@router.get(
    "/{conversation_id}/messages/{message_id}/audio/playlist",
    response_model=MessageAudioPlaylistOut,
)
async def message_audio_playlist(
    conversation_id: str,
    message_id: str,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    speech_service: SpeechAudioServiceDep,
) -> MessageAudioPlaylistOut:
    return await get_message_audio_playlist(
        session,
        current.account.id,
        conversation_id,
        message_id,
        speech_service,
        settings,
    )


@router.post("/{conversation_id}/end", response_model=EndConversationOut)
async def end(
    conversation_id: str,
    current: CurrentAuthDep,
    session: SessionDep,
) -> EndConversationOut:
    return await end_conversation(session, current.account.id, conversation_id)


@router.post("/{conversation_id}/help", response_model=HelpResponse)
async def help(
    conversation_id: str,
    payload: HelpRequest,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    agent: HelpAgentDep,
    speech_service: SpeechAudioServiceDep,
    _: TalkRateLimitDep,
) -> HelpResponse:
    return await help_expression(
        session,
        current.account.id,
        conversation_id,
        payload,
        agent,
        speech_service,
        settings,
    )
