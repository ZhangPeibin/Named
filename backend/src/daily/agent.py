from collections.abc import Awaitable, Callable
from functools import lru_cache
from typing import Protocol

from agents import AgentFailed as AgentFailed
from agents import AgentRuntime, AgentSpec, get_agent_runtime, register
from ai import AINotConfigured
from daily.schemas import DailyReadAgentOutput
from errors import ApiError


class DailyReadAgent(Protocol):
    async def write(
        self,
        *,
        target_words: list[str],
        native_language: str,
        theme: str,
        learner_context: str,
    ) -> DailyReadAgentOutput: ...


SYSTEM_PROMPT = """
You write a short daily reading for the companion's learner in Named.

Write one short, gentle daily reading that gives the learner a reason to listen
and read again.

Requirements:
- Use 220-320 words of simple, natural A2-B1 English.
- Use every target word naturally. Do not force awkward sentences.
- Write 12-16 short sentences, about 20 words each.
- The passage must be 220-320 words. Count the words before returning.
- Open with a concrete image, small question, or hint of tension.
- Include one small turn, discovery, or change; do not explain a moral.
- Use at least two concrete sensory details.
- End on an image or a quiet line, not a summary of life advice.
- Make the text coherent and pleasant to read aloud.
- Do not mention the learner, the target words, Named, or the exercise.
- Do not invent personal facts about the learner.
- Use the learner context only to choose a fitting theme, tone, and links
  between target words; never state the learner's personal facts as story
  content.
- Return plain text only, with no Markdown.
- title is a short, inviting title.
- question is one optional simple comprehension or reflection question.
- target_words must list only the target words actually used.
""".strip()


SPEC = register(
    AgentSpec(
        name="daily_read",
        prompt_version="daily-read-v2",
        system_prompt=SYSTEM_PROMPT,
        output_type=DailyReadAgentOutput,
        error_code="daily_read_failed",
        error_message="The daily reading agent failed.",
    )
)


class DailyStreamAgent(Protocol):
    async def stream_write(
        self,
        *,
        target_words: list[str],
        native_language: str,
        theme: str,
        learner_context: str,
        emit: Callable[[str], Awaitable[None]],
    ) -> DailyReadAgentOutput: ...


def _daily_prompt(
    *,
    target_words: list[str],
    native_language: str,
    theme: str,
    learner_context: str,
) -> str:
    return (
        f"Story theme: {theme}\n"
        f"Target words: {', '.join(target_words)}\n"
        f"Learner native language: {native_language}\n\n"
        f"Learner context (do not reuse personal facts as story content):\n"
        f"{learner_context or '(none)'}"
    )


class PydanticAIDailyReadAgent:
    def __init__(self, runtime: AgentRuntime) -> None:
        self._runtime = runtime

    async def write(
        self,
        *,
        target_words: list[str],
        native_language: str,
        theme: str,
        learner_context: str,
    ) -> DailyReadAgentOutput:
        return await self._runtime.run(
            SPEC,
            _daily_prompt(
                target_words=target_words,
                native_language=native_language,
                theme=theme,
                learner_context=learner_context,
            ),
        )


class PydanticAIDailyStreamAgent:
    def __init__(self, runtime: AgentRuntime) -> None:
        self._runtime = runtime

    async def stream_write(
        self,
        *,
        target_words: list[str],
        native_language: str,
        theme: str,
        learner_context: str,
        emit: Callable[[str], Awaitable[None]],
    ) -> DailyReadAgentOutput:
        prompt = _daily_prompt(
            target_words=target_words,
            native_language=native_language,
            theme=theme,
            learner_context=learner_context,
        )
        previous = ""

        async def on_partial(partial: DailyReadAgentOutput) -> None:
            nonlocal previous
            passage = getattr(partial, "passage", None)
            if not isinstance(passage, str) or not passage.startswith(previous):
                return
            delta = passage[len(previous) :]
            previous = passage
            if delta:
                await emit(delta)

        return await self._runtime.stream_partial(SPEC, prompt, on_partial=on_partial)


@lru_cache
def get_daily_read_agent() -> DailyReadAgent:
    try:
        return PydanticAIDailyReadAgent(get_agent_runtime())
    except AINotConfigured as exc:
        raise ApiError(
            "AI provider is not configured.",
            status_code=503,
            code="ai_not_configured",
        ) from exc


@lru_cache
def get_daily_stream_agent() -> DailyStreamAgent:
    return PydanticAIDailyStreamAgent(get_agent_runtime())
