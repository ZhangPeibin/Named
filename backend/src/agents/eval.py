from __future__ import annotations

import re
from typing import Any

_WORD_RE = re.compile(r"[A-Za-z0-9'-]+")
_ALLOWED_INTENTS = {"open_words", "start_challenge", "view_challenges", "none"}


def _has_markdown(text: str) -> bool:
    return "**" in text or text.lstrip().startswith("#")


def _words(text: str) -> int:
    return len(_WORD_RE.findall(text))


def validate_output(
    agent: str,
    output: Any,
    *,
    expected_lines: int | None = None,
) -> list[str]:
    errors: list[str] = []

    if agent == "talk":
        reply = getattr(output, "reply", "")
        if not reply.strip():
            errors.append("reply is empty")
        if _has_markdown(reply):
            errors.append("reply contains Markdown")
        if len(getattr(output, "corrections", [])) > 2:
            errors.append("more than 2 corrections")
        if len(getattr(output, "annotations", [])) > 2:
            errors.append("more than 2 annotations")
        if len(getattr(output, "memories", [])) > 3:
            errors.append("more than 3 memories")
    elif agent in {"help", "talk_opener"}:
        text = getattr(output, "reply", None) or getattr(output, "natural_english", "")
        if not text.strip():
            errors.append("text is empty")
        if _has_markdown(text):
            errors.append("text contains Markdown")
    elif agent == "discovery":
        focus = getattr(output, "focus", None)
        if focus is None or not getattr(focus, "label_en", "").strip():
            errors.append("focus label is empty")
        word = getattr(output, "word", None)
        scene = getattr(output, "scene", None)
        if word is not None and scene is not None:
            errors.append("both word and scene are present")
        if word is None and scene is None:
            errors.append("neither word nor scene is present")
        if word is not None and focus is not None:
            if getattr(word, "spelling", "").strip().lower() != focus.label_en.strip().lower():
                errors.append("word spelling does not match focus label")
    elif agent == "question":
        if not getattr(output, "answer", "").strip():
            errors.append("answer is empty")
        if not getattr(output, "native_explanation", "").strip():
            errors.append("native_explanation is empty")
        if len(getattr(output, "follow_up_suggestions", [])) > 2:
            errors.append("more than 2 follow-up suggestions")
    elif agent == "sentence":
        if not getattr(output, "natural_english", "").strip():
            errors.append("natural_english is empty")
        if len(getattr(output, "chunks", [])) > 4:
            errors.append("more than 4 chunks")
        if len(getattr(output, "key_words", [])) > 6:
            errors.append("more than 6 key words")
    elif agent == "practice":
        if not getattr(output, "reply", "").strip():
            errors.append("reply is empty")
    elif agent == "daily_read":
        passage = getattr(output, "passage", "")
        count = _words(passage)
        if not 120 <= count <= 400:
            errors.append(f"passage word count {count} is outside 120-400")
        if not getattr(output, "title", "").strip():
            errors.append("title is empty")
    elif agent == "daily_translation":
        translations = getattr(output, "translations", [])
        if expected_lines is not None and len(translations) != expected_lines:
            errors.append(f"expected {expected_lines} translations, got {len(translations)}")
    elif agent == "word_card":
        if not getattr(output, "spelling", "").strip():
            errors.append("spelling is empty")
        if not getattr(output, "senses", []):
            errors.append("no senses")
    elif agent == "word_lookup":
        word = getattr(output, "english_word", "").strip()
        if not word:
            errors.append("english_word is empty")
        if len(word.split()) != 1:
            errors.append("english_word must be a single word")
    elif agent == "intent":
        if getattr(output, "intent", None) not in _ALLOWED_INTENTS:
            errors.append("invalid intent")
    elif agent == "memory_extractor":
        facts = getattr(output, "facts", [])
        if len(facts) > 5:
            errors.append("more than 5 facts")
        for fact in facts:
            if not getattr(fact, "evidence", "").strip():
                errors.append("fact has no evidence")
                break
    elif agent == "photo_scan":
        objects = getattr(output, "objects", [])
        if len(objects) > 6:
            errors.append("more than 6 objects")
        for obj in objects:
            box = getattr(obj, "box", [])
            if len(box) != 4 or any(not 0 <= value <= 1 for value in box):
                errors.append("invalid bounding box")
                break
    return errors
