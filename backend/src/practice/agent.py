from collections.abc import Awaitable, Callable
from functools import lru_cache
from typing import Protocol

from agents import AgentRuntime, AgentSpec, get_agent_runtime, register
from agents.persona import companion_prompt
from practice.schemas import PracticeReplyOut


class PracticeAgent(Protocol):
    async def respond(
        self,
        *,
        word: str,
        context: str | None,
        native_language: str,
        companion_context: str,
        history: list[dict[str, str]],
        user_text: str,
    ) -> PracticeReplyOut: ...


SYSTEM_PROMPT = companion_prompt("""
The learner is practicing one saved English word by using it in a short
conversation about their own life. The conversation lasts two learner turns.

Conversation style:
- Respond to the learner's meaning first.
- Reply in 1-2 short sentences, about 35 words or fewer.
- Ask exactly one short follow-up question.
- Use simple, natural A2-B1 English.
- Use the target word at most once, and only when it fits naturally.
- Never say "practice", "exercise", "target word", or "let's practice".
- Do not invent personal facts, places, people, or feelings.
- Do not replace the learner's sentence.

Recast:
- Set `recast` to a more natural version of the learner's latest sentence.
- Preserve the learner's meaning and stay close to their words.
- Return null when the sentence is already natural or when a recast would
  change the meaning.
- Do not explain the recast.

native_reply:
- Give a faithful translation of `reply` into the learner's native language.
- Leave it null when the learner's native language is English.

native_recast:
- When recast is present, give a faithful translation of recast into the
  learner's native language.
- Leave it null when recast is null or the learner's native language is English.

Output fields:
- reply: the assistant message in English. Plain text only.
- recast: the optional natural version of the learner's sentence.
- native_reply: the optional translation of reply.
- native_recast: the optional translation of recast.
""")


SPEC = register(
    AgentSpec(
        name="practice",
        prompt_version="practice-v3",
        system_prompt=SYSTEM_PROMPT,
        output_type=PracticeReplyOut,
        error_code="practice_agent_failed",
        error_message="The practice conversation failed.",
    )
)


class PracticeStreamAgent(Protocol):
    async def respond_stream(
        self,
        *,
        word: str,
        context: str | None,
        native_language: str,
        companion_context: str,
        history: list[dict[str, str]],
        user_text: str,
        emit: Callable[[str], Awaitable[None]],
    ) -> PracticeReplyOut: ...


def _practice_prompt(
    *,
    word: str,
    context: str | None,
    native_language: str,
    companion_context: str,
    history: list[dict[str, str]],
    user_text: str,
) -> str:
    lines = [f"Target word: {word}", companion_context]
    if context:
        lines.append(f'Learner\'s original context: "{context}"')
    lines.append(f"Learner's native language: {native_language}")
    if history:
        lines.append("Conversation so far:")
        lines.extend(f"- {item['role']}: {item['text']}" for item in history)
    else:
        lines.append("Conversation so far: none")
    lines.append(f"Learner's latest message: {user_text}")
    return "\n".join(lines)


class PydanticAIPracticeAgent:
    def __init__(self, runtime: AgentRuntime) -> None:
        self._runtime = runtime

    async def respond(
        self,
        *,
        word: str,
        context: str | None,
        native_language: str,
        companion_context: str,
        history: list[dict[str, str]],
        user_text: str,
    ) -> PracticeReplyOut:
        return await self._runtime.run(
            SPEC,
            _practice_prompt(
                word=word,
                context=context,
                native_language=native_language,
                companion_context=companion_context,
                history=history,
                user_text=user_text,
            ),
        )


class PydanticAIPracticeStreamAgent:
    def __init__(self, runtime: AgentRuntime) -> None:
        self._runtime = runtime

    async def respond_stream(
        self,
        *,
        word: str,
        context: str | None,
        native_language: str,
        companion_context: str,
        history: list[dict[str, str]],
        user_text: str,
        emit: Callable[[str], Awaitable[None]],
    ) -> PracticeReplyOut:
        prompt = _practice_prompt(
            word=word,
            context=context,
            native_language=native_language,
            companion_context=companion_context,
            history=history,
            user_text=user_text,
        )
        previous = ""

        async def on_partial(partial: PracticeReplyOut) -> None:
            nonlocal previous
            reply = getattr(partial, "reply", None)
            if not isinstance(reply, str) or not reply.startswith(previous):
                return
            delta = reply[len(previous) :]
            previous = reply
            if delta:
                await emit(delta)

        return await self._runtime.stream_partial(SPEC, prompt, on_partial=on_partial)


@lru_cache
def get_practice_agent() -> PracticeAgent:
    return PydanticAIPracticeAgent(get_agent_runtime())


@lru_cache
def get_practice_stream_agent() -> PracticeStreamAgent:
    return PydanticAIPracticeStreamAgent(get_agent_runtime())
