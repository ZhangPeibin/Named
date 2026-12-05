#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import asyncio

from agents.eval import validate_output
from assistant.agent import get_intent_agent
from daily.agent import get_daily_read_agent
from daily.schemas import DailyTranslationAgentOutput
from daily.translation_agent import get_daily_translation_agent
from discovery.agent import get_discovery_agent
from discovery.word_card_agent import get_word_card_agent
from discovery.word_lookup_agent import WordLookupOutput, get_word_lookup_agent
from memory.agent import get_fact_extractor
from practice.agent import get_practice_agent
from question.agent import get_question_agent
from sentence.agent import get_sentence_agent
from talk.agent import get_help_agent, get_opener_agent, get_talk_agent


async def run() -> int:
    failures = 0
    results: list[tuple[str, object, int | None]] = []

    results.append(("intent", await get_intent_agent().route("show my words"), None))
    word = await get_word_lookup_agent().resolve(text="树", native_language="zh")
    results.append(("word_lookup", WordLookupOutput(english_word=word), None))
    results.append(
        ("word_card", await get_word_card_agent().generate(word="tree", native_language="zh"), None)
    )
    results.append(("discovery", await get_discovery_agent().analyze("树", "zh"), None))
    results.append(
        (
            "sentence",
            await get_sentence_agent().explain(
                text="I have went to the park yesterday.",
                native_language="zh",
            ),
            None,
        )
    )
    results.append(
        (
            "talk",
            await get_talk_agent().respond(
                native_language="zh",
                focus_context="Word: tree",
                learner_context="",
                companion_context="Companion name: (none)",
                history=[],
                user_text="I am grow mint on my balcony.",
            ),
            None,
        )
    )
    results.append(
        (
            "talk_opener",
            await get_opener_agent().open(
                native_language="zh",
                focus_context="Word: tree",
                learner_context="",
                companion_name="Momo",
                companion_gender=None,
                companion_hobby=None,
                first_conversation=True,
            ),
            None,
        )
    )
    results.append(
        (
            "help",
            await get_help_agent().suggest(
                native_language="zh",
                focus_context="Word: tree",
                learner_context="",
                companion_context="Companion name: Momo",
                history=[],
                user_text="我想说这棵树很漂亮",
            ),
            None,
        )
    )
    results.append(
        (
            "question",
            await get_question_agent().ask(
                text="Why is would used here?",
                native_language="zh",
                companion_context="Companion name: Momo",
            ),
            None,
        )
    )
    results.append(
        (
            "practice",
            await get_practice_agent().respond(
                word="tree",
                context="I saw a tree today.",
                native_language="zh",
                companion_context="Companion name: Momo",
                history=[],
                user_text="I saw a tree yesterday.",
            ),
            None,
        )
    )
    results.append(
        (
            "daily_read",
            await get_daily_read_agent().write(
                target_words=["tree"],
                native_language="zh",
                theme="a quiet morning",
                learner_context="",
            ),
            None,
        )
    )
    translations = await get_daily_translation_agent().translate(
        sentences=["I saw a tree.", "It was quiet."],
        native_language="zh",
    )
    results.append(
        (
            "daily_translation",
            DailyTranslationAgentOutput(translations=translations),
            2,
        )
    )
    results.append(
        (
            "memory_extractor",
            await get_fact_extractor().extract(
                user_text="I live in Shanghai.",
                native_language="zh",
            ),
            None,
        )
    )

    for agent, output, expected_lines in results:
        errors = validate_output(agent, output, expected_lines=expected_lines)
        if errors:
            failures += 1
            print(f"FAIL {agent}: {'; '.join(errors)}")
        else:
            print(f"PASS {agent}")

    print(f"\n{len(results) - failures}/{len(results)} cases passed")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run golden agent evaluations against the configured provider."
    )
    parser.add_argument(
        "--list", action="store_true", help="List the cases without calling the provider."
    )
    args = parser.parse_args()
    if args.list:
        for name in (
            "intent",
            "word_lookup",
            "word_card",
            "discovery",
            "sentence",
            "talk",
            "talk_opener",
            "help",
            "question",
            "practice",
            "daily_read",
            "daily_translation",
            "memory_extractor",
        ):
            print(name)
        return 0
    try:
        return asyncio.run(run())
    except Exception as exc:
        print(f"Golden eval could not start: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
