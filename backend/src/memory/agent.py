from __future__ import annotations

from datetime import date
from functools import lru_cache
from typing import Protocol

from pydantic import BaseModel, Field

from agents import AgentRuntime, AgentSpec, get_agent_runtime, register
from clock import utcnow
from memory.facts import FactCandidate


class FactExtractionOutput(BaseModel):
    facts: list[FactCandidate] = Field(default_factory=list, max_length=5)


class FactExtractor(Protocol):
    async def extract(
        self,
        *,
        user_text: str,
        native_language: str,
        today: date | None = None,
    ) -> FactExtractionOutput: ...


SYSTEM_PROMPT = """
You extract durable facts from a learner's message for an English-learning companion.

Return zero to five facts. Extract only what the learner explicitly states. Do not infer
facts from questions, examples, role-play, or hypotheticals. If there is no durable fact,
return an empty list.

For each fact:
- subject_type: learner, companion, relation, named_person, group, or unknown.
- subject_key: learner; companion; relation:<relation>; person:<name>; group:<group>.
- subject_label: the phrase the learner used, for example "my sister".
- subject_mention: the exact words from the message that name the subject.
- predicate: residence, job, school, relationship, or name.
- value: the value only, for example "Shanghai" or "teacher". Do not repeat the predicate.
- effective_time: an ISO date (YYYY-MM-DD) only when the message makes the time clear.
  Otherwise null. Use the supplied current date to resolve phrases like "last month".
- time_precision: day, month, year, or unknown.
- evidence: the exact quote from the learner's message that supports the fact.
- hedged: true when the learner sounds uncertain, for example "I think" or "maybe".
- intent: assert for a current fact, historical for a past fact, retract for "no longer".
- confidence: 0 to 1.

Subject rules:
- I, my, me refer to the learner.
- "my sister" is relation:sister. If the learner gives a name, use relation:sister:<name>.
- In Talk, "you" and "your" refer to the companion.
- A proper name is person:<lowercase name>, unless the learner says it is a relation.
- "my company" is group:company.
- If the subject is an ambiguous pronoun such as "she" or "they", use unknown.

Do not extract:
- the learner's own name as a residence, job, school, or relationship fact;
- facts about other people unless the learner explicitly states them;
- temporary states such as hunger, mood, or weather;
- anything the learner did not say.

Return only the structured result. Evidence and subject_mention must be copied exactly.
""".strip()


SPEC = register(
    AgentSpec(
        name="memory_extractor",
        prompt_version="memory-extractor-v1",
        system_prompt=SYSTEM_PROMPT,
        output_type=FactExtractionOutput,
        error_code="memory_extractor_failed",
        error_message="The memory extractor failed.",
        timeout_seconds=12.0,
        max_attempts=1,
    )
)


class PydanticAIFactExtractor:
    def __init__(self, runtime: AgentRuntime) -> None:
        self._runtime = runtime

    async def extract(
        self,
        *,
        user_text: str,
        native_language: str,
        today: date | None = None,
    ) -> FactExtractionOutput:
        current_date = today or utcnow().date()
        prompt = (
            f"Current date: {current_date.isoformat()}\n"
            f"Learner native language: {native_language}\n\n"
            f"Learner message:\n{user_text}"
        )
        return await self._runtime.run(SPEC, prompt)


@lru_cache
def get_fact_extractor() -> FactExtractor:
    return PydanticAIFactExtractor(get_agent_runtime())
