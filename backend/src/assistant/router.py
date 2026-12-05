from typing import Annotated

from fastapi import APIRouter, Depends

from agents import AgentFailed, agent_api_error
from agents.cache import content_cache, make_cache_key, normalize_input, prompt_hash
from assistant.agent import SPEC as INTENT_SPEC
from assistant.agent import IntentAgent, get_intent_agent
from assistant.schemas import AssistantIntentOut, AssistantIntentRequest
from auth.router import CurrentAuthDep, SessionDep, SettingsDep
from ratelimit import IntentRateLimitDep

router = APIRouter(prefix="/assistant", tags=["assistant"])
IntentAgentDep = Annotated[IntentAgent, Depends(get_intent_agent)]


@router.post("/route", response_model=AssistantIntentOut)
async def route_input(
    payload: AssistantIntentRequest,
    current: CurrentAuthDep,
    session: SessionDep,
    settings: SettingsDep,
    agent: IntentAgentDep,
    _: IntentRateLimitDep,
) -> AssistantIntentOut:
    del current
    key = make_cache_key(
        agent=INTENT_SPEC.name,
        prompt=prompt_hash(INTENT_SPEC.system_prompt),
        model=settings.ai_model,
        normalized_input=normalize_input(payload.text),
    )
    cached = await content_cache.get(session, key)
    if cached is not None:
        return AssistantIntentOut.model_validate(cached)

    try:
        result = await agent.route(payload.text)
    except AgentFailed as exc:
        raise agent_api_error(exc, INTENT_SPEC) from exc

    await content_cache.put(
        session,
        key,
        agent=INTENT_SPEC.name,
        prompt=prompt_hash(INTENT_SPEC.system_prompt),
        model=settings.ai_model,
        payload=result.model_dump(mode="json"),
        ttl_seconds=86400,
    )
    await session.commit()
    return result
