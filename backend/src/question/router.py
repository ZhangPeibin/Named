from typing import Annotated

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import StreamingResponse

from agents.rollout import require_stream_canary
from auth.router import CurrentAuthDep, SessionDep, SettingsDep
from errors import ApiError
from question.agent import (
    QuestionAgent,
    QuestionStreamAgent,
    get_question_agent,
    get_question_stream_agent,
)
from question.schemas import (
    QuestionAskIn,
    QuestionFeedbackIn,
    QuestionFollowUpIn,
    QuestionMessageOut,
    QuestionThreadListOut,
    QuestionThreadOut,
)
from question.service import (
    ask_question,
    delete_thread,
    follow_up,
    get_thread,
    list_threads,
    set_feedback,
    stream_ask_question,
)
from ratelimit import TalkRateLimitDep
from sse import encode_sse

router = APIRouter(prefix="/questions", tags=["questions"])
QuestionAgentDep = Annotated[QuestionAgent, Depends(get_question_agent)]
QuestionStreamAgentDep = Annotated[QuestionStreamAgent, Depends(get_question_stream_agent)]


@router.post("", response_model=QuestionThreadOut, status_code=status.HTTP_201_CREATED)
async def create_question(
    payload: QuestionAskIn,
    current: CurrentAuthDep,
    session: SessionDep,
    agent: QuestionAgentDep,
    _: TalkRateLimitDep,
) -> QuestionThreadOut:
    return await ask_question(
        session,
        account_id=current.account.id,
        text=payload.text.strip(),
        context=payload.context,
        agent=agent,
    )


@router.post("/stream")
async def stream_question(
    payload: QuestionAskIn,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    agent: QuestionStreamAgentDep,
    _: TalkRateLimitDep,
) -> StreamingResponse:
    require_stream_canary("question.stream", current.account.id, settings)

    async def events():
        try:
            async for event, data in stream_ask_question(
                session,
                account_id=current.account.id,
                text=payload.text.strip(),
                context=payload.context,
                agent=agent,
            ):
                yield encode_sse(event, data)
        except ApiError as exc:
            yield encode_sse("error", {"code": exc.code, "message": exc.message})
        except Exception:
            yield encode_sse(
                "error",
                {
                    "code": "stream_failed",
                    "message": "The question stream failed.",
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


@router.get("", response_model=QuestionThreadListOut)
async def read_questions(
    current: CurrentAuthDep,
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=50)] = 30,
) -> QuestionThreadListOut:
    return QuestionThreadListOut(
        items=await list_threads(
            session,
            account_id=current.account.id,
            limit=limit,
        )
    )


@router.get("/{thread_id}", response_model=QuestionThreadOut)
async def read_question(
    thread_id: str,
    current: CurrentAuthDep,
    session: SessionDep,
) -> QuestionThreadOut:
    return await get_thread(
        session,
        account_id=current.account.id,
        thread_id=thread_id,
    )


@router.post("/{thread_id}/messages", response_model=QuestionThreadOut)
async def create_follow_up(
    thread_id: str,
    payload: QuestionFollowUpIn,
    current: CurrentAuthDep,
    session: SessionDep,
    agent: QuestionAgentDep,
    _: TalkRateLimitDep,
) -> QuestionThreadOut:
    return await follow_up(
        session,
        account_id=current.account.id,
        thread_id=thread_id,
        text=payload.text.strip(),
        agent=agent,
    )


@router.delete("/{thread_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_question(
    thread_id: str,
    current: CurrentAuthDep,
    session: SessionDep,
) -> None:
    await delete_thread(
        session,
        account_id=current.account.id,
        thread_id=thread_id,
    )


@router.post(
    "/{thread_id}/messages/{message_id}/feedback",
    response_model=QuestionMessageOut,
)
async def update_question_feedback(
    thread_id: str,
    message_id: str,
    payload: QuestionFeedbackIn,
    current: CurrentAuthDep,
    session: SessionDep,
) -> QuestionMessageOut:
    return await set_feedback(
        session,
        account_id=current.account.id,
        thread_id=thread_id,
        message_id=message_id,
        feedback=payload.feedback,
    )
