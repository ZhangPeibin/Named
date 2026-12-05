from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from agents.rollout import require_stream_canary
from auth.router import CurrentAuthDep, SessionDep, SettingsDep
from errors import ApiError
from practice.agent import (
    PracticeAgent,
    PracticeStreamAgent,
    get_practice_agent,
    get_practice_stream_agent,
)
from practice.schemas import (
    PracticeCompleteOut,
    PracticeReplyIn,
    PracticeReplyOut,
    PracticeWordOut,
)
from practice.service import (
    complete_practice,
    get_next_practice,
    practice_reply,
    stream_practice_reply,
)
from sse import encode_sse
from tts.deps import WordAudioServiceDep

router = APIRouter(prefix="/practice", tags=["practice"])

PracticeAgentDep = Annotated[PracticeAgent, Depends(get_practice_agent)]
PracticeStreamAgentDep = Annotated[PracticeStreamAgent, Depends(get_practice_stream_agent)]


@router.get("/next", response_model=PracticeWordOut)
async def next_word(
    current: CurrentAuthDep,
    session: SessionDep,
    audio_service: WordAudioServiceDep,
) -> PracticeWordOut:
    return await get_next_practice(session, current.account.id, audio_service)


@router.post("/{word_id}/complete", response_model=PracticeCompleteOut)
async def complete(
    word_id: str,
    current: CurrentAuthDep,
    session: SessionDep,
) -> PracticeCompleteOut:
    return await complete_practice(session, current.account.id, word_id)


@router.post("/{word_id}/reply/stream")
async def reply_stream(
    word_id: str,
    payload: PracticeReplyIn,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    agent: PracticeStreamAgentDep,
) -> StreamingResponse:
    require_stream_canary("practice.stream", current.account.id, settings)

    async def events():
        try:
            async for event, data in stream_practice_reply(
                session,
                current.account.id,
                word_id,
                payload,
                agent,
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
                    "message": "The practice stream failed.",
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


@router.post("/{word_id}/reply", response_model=PracticeReplyOut)
async def reply(
    word_id: str,
    payload: PracticeReplyIn,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    agent: PracticeAgentDep,
) -> PracticeReplyOut:
    return await practice_reply(
        session,
        current.account.id,
        word_id,
        payload,
        agent,
        settings,
    )
