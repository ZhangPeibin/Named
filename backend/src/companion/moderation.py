import re
import unicodedata

import regex

RESERVED_NAMES = frozenset(
    {
        "admin",
        "assistant",
        "chatgpt",
        "gpt",
        "milo",
        "named",
        "openai",
        "system",
    }
)

BLOCKED_TERMS = frozenset(
    {
        "asshole",
        "bastard",
        "bitch",
        "blowjob",
        "cunt",
        "dick",
        "faggot",
        "fuck",
        "nazi",
        "nigga",
        "nigger",
        "pussy",
        "rape",
        "retard",
        "slut",
        "whore",
    }
)

_BLOCKED_CJK = (
    "傻逼",
    "操你",
    "贱人",
    "婊子",
    "鸡巴",
    "妈卖批",
)

_WORD_SPLIT = re.compile(r"[^a-z0-9]+")
_GRAPHEMES = regex.compile(r"\X")
_FORMAT_KEEP = frozenset({"\u200c", "\u200d"})


def clean_text(value: str) -> str:
    normalized = unicodedata.normalize("NFKC", value)
    cleaned: list[str] = []
    for char in normalized:
        category = unicodedata.category(char)
        if char in "\r\n\t" or category == "Cc":
            cleaned.append(" ")
        elif category == "Cf" and char not in _FORMAT_KEEP:
            continue
        elif char in {'"', "`"}:
            cleaned.append(" ")
        elif char == "'":
            cleaned.append("\u2019")
        else:
            cleaned.append(char)
    return " ".join("".join(cleaned).split())


def grapheme_length(value: str) -> int:
    return len(_GRAPHEMES.findall(value))


def _normalize(value: str) -> str:
    return clean_text(value).casefold()


def _tokens(value: str) -> set[str]:
    return {token for token in _WORD_SPLIT.split(value) if token}


def name_is_allowed(name: str) -> bool:
    normalized = _normalize(name)
    if not normalized:
        return False
    tokens = _tokens(normalized)
    if tokens & RESERVED_NAMES or tokens & BLOCKED_TERMS:
        return False
    return not any(term in normalized for term in _BLOCKED_CJK)


def hobby_is_allowed(hobby: str) -> bool:
    normalized = _normalize(hobby)
    if not normalized:
        return True
    if _tokens(normalized) & BLOCKED_TERMS:
        return False
    return not any(term in normalized for term in _BLOCKED_CJK)
