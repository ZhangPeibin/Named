from __future__ import annotations

import hashlib

from config import Settings
from errors import ApiError


def bucket(flag: str, subject: str) -> int:
    digest = hashlib.sha256(f"{flag}:{subject}".encode()).hexdigest()
    return int(digest[:8], 16) % 100


def in_canary(flag: str, subject: str, percent: int) -> bool:
    if percent <= 0:
        return False
    if percent >= 100:
        return True
    return bucket(flag, subject) < percent


def require_stream_canary(flag: str, account_id: str, settings: Settings) -> None:
    if in_canary(flag, account_id, settings.agent_stream_canary_percent):
        return
    raise ApiError(
        "Streaming is not enabled for this account.",
        status_code=404,
        code="stream_not_enabled",
    )
