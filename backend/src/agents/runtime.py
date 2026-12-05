import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any, Protocol, TypeVar

from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.exceptions import (
    ModelAuthenticationError,
    ModelConnectionError,
    ModelContextWindowExceededError,
    ModelNotFoundError,
    ModelRateLimitError,
    ModelRequestRejectedError,
    ModelServerError,
    ModelUnavailableError,
    UsageLimitExceeded,
    UserError,
)

from agents.errors import AgentFailed, AgentTimeout
from agents.spec import AgentSpec
from config import Settings

OutputT = TypeVar("OutputT", bound=BaseModel)

logger = logging.getLogger("named.agent")


class RunnableAgent(Protocol):
    async def run(self, prompt: Any, *, timeout: float | None = None) -> Any: ...


AgentFactory = Callable[[AgentSpec[Any]], RunnableAgent]

_NON_RETRYABLE = (
    ModelAuthenticationError,
    ModelContextWindowExceededError,
    ModelNotFoundError,
    ModelRequestRejectedError,
    UsageLimitExceeded,
    UserError,
)

_RETRYABLE = (
    TimeoutError,
    ModelConnectionError,
    ModelRateLimitError,
    ModelServerError,
    ModelUnavailableError,
)


def is_retryable_error(error: BaseException) -> bool:
    if isinstance(error, _NON_RETRYABLE):
        return False
    return isinstance(error, _RETRYABLE)


class AgentRuntime:
    def __init__(
        self,
        model: Any,
        model_settings: Any,
        settings: Settings,
        *,
        agent_factory: AgentFactory | None = None,
        model_name: str | None = None,
    ) -> None:
        self._model = model
        self._model_settings = model_settings
        self._settings = settings
        self._model_name = model_name or getattr(model, "model_name", None) or settings.ai_model
        self._agent_factory = agent_factory or self._build_pydantic_agent
        self._agents: dict[str, RunnableAgent] = {}

    def _build_pydantic_agent(self, spec: AgentSpec[Any]) -> RunnableAgent:
        return Agent(
            self._model,
            output_type=spec.output_type,
            system_prompt=spec.system_prompt,
            name=spec.name,
            model_settings=self._model_settings,
        )

    def agent_for(self, spec: AgentSpec[Any]) -> RunnableAgent:
        agent = self._agents.get(spec.name)
        if agent is None:
            agent = self._agent_factory(spec)
            self._agents[spec.name] = agent
        return agent

    async def stream(
        self,
        spec: AgentSpec[OutputT],
        prompt: Any,
        *,
        on_delta: Callable[[str], Awaitable[None]],
    ) -> OutputT:
        agent = self.agent_for(spec)
        timeout = (
            spec.timeout_seconds
            if spec.timeout_seconds is not None
            else self._settings.ai_agent_timeout_seconds
        )
        prompt_version = spec.prompt_version or self._settings.ai_prompt_version
        started_at = time.perf_counter()
        first_delta_at: float | None = None
        previous = ""

        try:
            async with agent.run_stream(  # type: ignore[attr-defined]
                prompt,
                timeout=timeout,
            ) as result:
                async for partial in result.stream_output(debounce_by=None):
                    text = getattr(partial, "reply", None)
                    if not isinstance(text, str) or not text:
                        continue
                    if text.startswith(previous):
                        delta = text[len(previous) :]
                    else:
                        delta = text
                    previous = text
                    if delta:
                        if first_delta_at is None:
                            first_delta_at = time.perf_counter()
                        await on_delta(delta)
                output = await result.get_output()
        except Exception as exc:
            logger.warning(
                "agent stream failed agent=%s prompt_version=%s model=%s error=%s",
                spec.name,
                prompt_version,
                self._model_name,
                type(exc).__name__,
            )
            raise self._failure(spec, 1, exc) from exc

        from agents.metrics import counter, observe

        latency_ms = (time.perf_counter() - started_at) * 1000
        usage = getattr(result, "usage", None)
        input_tokens = getattr(usage, "input_tokens", None)
        output_tokens = getattr(usage, "output_tokens", None)
        if first_delta_at is not None:
            observe(
                "agent_ttft_ms",
                (first_delta_at - started_at) * 1000,
                {"agent": spec.name, "model": self._model_name},
            )
        observe(
            "agent_latency_ms",
            latency_ms,
            {"agent": spec.name, "model": self._model_name},
        )
        counter(
            "agent_runs_total",
            {"agent": spec.name, "model": self._model_name, "outcome": "ok", "mode": "stream"},
        )
        if isinstance(input_tokens, int):
            counter(
                "agent_input_tokens_total",
                {"agent": spec.name, "model": self._model_name},
                float(input_tokens),
            )
        if isinstance(output_tokens, int):
            counter(
                "agent_output_tokens_total",
                {"agent": spec.name, "model": self._model_name},
                float(output_tokens),
            )
        logger.info(
            "agent stream agent=%s prompt_version=%s model=%s latency_ms=%.1f "
            "input_tokens=%s output_tokens=%s outcome=ok",
            spec.name,
            prompt_version,
            self._model_name,
            latency_ms,
            input_tokens,
            output_tokens,
        )
        return output

    async def stream_partial(
        self,
        spec: AgentSpec[OutputT],
        prompt: Any,
        *,
        on_partial: Callable[[Any], Awaitable[None]],
    ) -> OutputT:
        agent = self.agent_for(spec)
        timeout = (
            spec.timeout_seconds
            if spec.timeout_seconds is not None
            else self._settings.ai_agent_timeout_seconds
        )
        prompt_version = spec.prompt_version or self._settings.ai_prompt_version
        started_at = time.perf_counter()
        first_partial_at: float | None = None

        try:
            async with agent.run_stream(  # type: ignore[attr-defined]
                prompt,
                timeout=timeout,
            ) as result:
                async for partial in result.stream_output(debounce_by=None):
                    if first_partial_at is None:
                        first_partial_at = time.perf_counter()
                    await on_partial(partial)
                output = await result.get_output()
        except Exception as exc:
            from agents.metrics import counter

            counter(
                "agent_errors_total",
                {
                    "agent": spec.name,
                    "model": self._model_name,
                    "error": type(exc).__name__,
                },
            )
            logger.warning(
                "agent partial stream failed agent=%s prompt_version=%s model=%s error=%s",
                spec.name,
                prompt_version,
                self._model_name,
                type(exc).__name__,
            )
            raise self._failure(spec, 1, exc) from exc

        from agents.metrics import counter, observe

        latency_ms = (time.perf_counter() - started_at) * 1000
        if first_partial_at is not None:
            observe(
                "agent_ttft_ms",
                (first_partial_at - started_at) * 1000,
                {"agent": spec.name, "model": self._model_name},
            )
        observe(
            "agent_latency_ms",
            latency_ms,
            {"agent": spec.name, "model": self._model_name},
        )
        counter(
            "agent_runs_total",
            {
                "agent": spec.name,
                "model": self._model_name,
                "outcome": "ok",
                "mode": "partial",
            },
        )
        logger.info(
            "agent partial stream agent=%s prompt_version=%s model=%s latency_ms=%.1f outcome=ok",
            spec.name,
            prompt_version,
            self._model_name,
            latency_ms,
        )
        return output

    async def run(self, spec: AgentSpec[OutputT], prompt: Any) -> OutputT:
        agent = self.agent_for(spec)
        timeout = (
            spec.timeout_seconds
            if spec.timeout_seconds is not None
            else self._settings.ai_agent_timeout_seconds
        )
        max_attempts = max(
            1,
            spec.max_attempts
            if spec.max_attempts is not None
            else self._settings.ai_agent_max_attempts,
        )
        prompt_version = spec.prompt_version or self._settings.ai_prompt_version
        started_at = time.perf_counter()

        attempt = 0
        while attempt < max_attempts:
            attempt += 1
            try:
                result = await agent.run(prompt, timeout=timeout)
            except Exception as exc:
                retryable = is_retryable_error(exc)
                logger.warning(
                    "agent run failed agent=%s prompt_version=%s model=%s attempt=%d "
                    "retryable=%s error=%s",
                    spec.name,
                    prompt_version,
                    self._model_name,
                    attempt,
                    retryable,
                    type(exc).__name__,
                )
                from agents.metrics import counter

                counter(
                    "agent_errors_total",
                    {
                        "agent": spec.name,
                        "model": self._model_name,
                        "error": type(exc).__name__,
                    },
                )
                if retryable and attempt < max_attempts:
                    await asyncio.sleep(self._settings.ai_agent_retry_backoff_seconds * attempt)
                    continue
                raise self._failure(spec, attempt, exc) from exc

            from agents.metrics import counter, observe

            latency_ms = (time.perf_counter() - started_at) * 1000
            usage = getattr(result, "usage", None)
            input_tokens = getattr(usage, "input_tokens", None)
            output_tokens = getattr(usage, "output_tokens", None)
            observe(
                "agent_latency_ms",
                latency_ms,
                {"agent": spec.name, "model": self._model_name},
            )
            counter(
                "agent_runs_total",
                {"agent": spec.name, "model": self._model_name, "outcome": "ok", "mode": "run"},
            )
            if isinstance(input_tokens, int):
                counter(
                    "agent_input_tokens_total",
                    {"agent": spec.name, "model": self._model_name},
                    float(input_tokens),
                )
            if isinstance(output_tokens, int):
                counter(
                    "agent_output_tokens_total",
                    {"agent": spec.name, "model": self._model_name},
                    float(output_tokens),
                )
            logger.info(
                "agent run agent=%s prompt_version=%s model=%s attempt=%d latency_ms=%.1f "
                "input_tokens=%s output_tokens=%s outcome=ok",
                spec.name,
                prompt_version,
                self._model_name,
                attempt,
                latency_ms,
                input_tokens,
                output_tokens,
            )
            return result.output

        raise AssertionError("Agent runtime exhausted attempts without a result.")

    def _failure(self, spec: AgentSpec[Any], attempt: int, exc: Exception) -> AgentFailed:
        message = f"{spec.name} agent failed"
        if isinstance(exc, TimeoutError):
            return AgentTimeout(message, agent=spec.name, attempts=attempt)
        return AgentFailed(message, agent=spec.name, attempts=attempt)
