import pytest

from agents.rollout import bucket, in_canary, require_stream_canary
from config import Settings
from errors import ApiError


def test_bucket_is_stable_and_bounded() -> None:
    assert bucket("talk.stream", "account-1") == bucket("talk.stream", "account-1")
    assert 0 <= bucket("talk.stream", "account-1") < 100


def test_canary_zero_and_hundred() -> None:
    assert in_canary("talk.stream", "account-1", 0) is False
    assert in_canary("talk.stream", "account-1", 100) is True


def test_canary_percent_is_deterministic() -> None:
    enabled = [
        subject
        for subject in (f"account-{index}" for index in range(200))
        if in_canary("talk.stream", subject, 25)
    ]
    assert 20 <= len(enabled) <= 80


def test_require_stream_canary_raises_when_disabled() -> None:
    settings = Settings(auth_secret="test", agent_stream_canary_percent=0)
    with pytest.raises(ApiError) as error:
        require_stream_canary("talk.stream", "account-1", settings)
    assert error.value.code == "stream_not_enabled"
    assert error.value.status_code == 404


def test_settings_reject_invalid_canary() -> None:
    with pytest.raises(ValueError):
        Settings(auth_secret="test", agent_stream_canary_percent=101)
