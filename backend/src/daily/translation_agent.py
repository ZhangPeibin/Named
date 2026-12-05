from functools import lru_cache
from typing import Protocol

from agents import AgentFailed, AgentRuntime, AgentSpec, get_agent_runtime, register
from ai import AINotConfigured
from daily.schemas import DailyTranslationAgentOutput
from errors import ApiError

TranslationFailed = AgentFailed


class DailyTranslationAgent(Protocol):
    async def translate(
        self,
        *,
        sentences: list[str],
        native_language: str,
    ) -> list[str]: ...


SYSTEM_PROMPT = """
You translate a short English reading into the learner's native language.

Rules:
- Translate every numbered sentence exactly once, in the same order.
- Keep the number of translations identical to the number of input sentences.
- Do not merge, split, skip, or add sentences.
- Preserve meaning, tone, names, and small details.
- Use natural, simple language for an English learner.
- Return plain text only, with no Markdown, numbering, or explanations.
""".strip()


SPEC = register(
    AgentSpec(
        name="daily_translation",
        prompt_version="daily-translation-v1",
        system_prompt=SYSTEM_PROMPT,
        output_type=DailyTranslationAgentOutput,
        error_code="daily_translation_failed",
        error_message="The daily translation agent failed.",
    )
)


class PydanticAIDailyTranslationAgent:
    def __init__(self, runtime: AgentRuntime) -> None:
        self._runtime = runtime

    async def translate(
        self,
        *,
        sentences: list[str],
        native_language: str,
    ) -> list[str]:
        numbered = "\n".join(f"{index + 1}. {sentence}" for index, sentence in enumerate(sentences))
        prompt = f"Learner native language: {native_language}\nSentences:\n{numbered}"
        result = await self._runtime.run(SPEC, prompt)
        return result.translations


@lru_cache
def get_daily_translation_agent() -> DailyTranslationAgent:
    try:
        return PydanticAIDailyTranslationAgent(get_agent_runtime())
    except AINotConfigured as exc:
        raise ApiError(
            "AI provider is not configured.",
            status_code=503,
            code="ai_not_configured",
        ) from exc
