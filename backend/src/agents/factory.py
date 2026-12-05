from functools import lru_cache

from agents.runtime import AgentRuntime
from ai import (
    AINotConfigured,
    build_fast_model,
    build_fast_model_settings,
    build_model,
    build_model_settings,
    build_vision_model,
    build_vision_model_settings,
)
from config import get_settings
from errors import ApiError


@lru_cache
def get_agent_runtime() -> AgentRuntime:
    settings = get_settings()
    try:
        model = build_model(settings)
    except AINotConfigured as exc:
        raise ApiError(
            "AI provider is not configured.",
            status_code=503,
            code="ai_not_configured",
        ) from exc
    return AgentRuntime(
        model,
        build_model_settings(settings),
        settings,
        model_name=settings.ai_model,
    )


@lru_cache
def get_fast_agent_runtime() -> AgentRuntime:
    settings = get_settings()
    try:
        model = build_fast_model(settings)
    except AINotConfigured as exc:
        raise ApiError(
            "AI provider is not configured.",
            status_code=503,
            code="ai_not_configured",
        ) from exc
    return AgentRuntime(
        model,
        build_fast_model_settings(settings),
        settings,
        model_name=settings.ai_fast_model or settings.ai_model,
    )


@lru_cache
def get_vision_agent_runtime() -> AgentRuntime:
    settings = get_settings()
    try:
        model = build_vision_model(settings)
    except AINotConfigured as exc:
        raise ApiError(
            "AI vision provider is not configured.",
            status_code=503,
            code="ai_not_configured",
        ) from exc
    return AgentRuntime(
        model,
        build_vision_model_settings(settings),
        settings,
        model_name=settings.ai_vision_model,
    )
