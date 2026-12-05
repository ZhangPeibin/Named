from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Named API"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "mysql+asyncmy://named:named@127.0.0.1:3306/named?charset=utf8mb4"

    auth_secret: str = "dev-only-change-me"
    auth_code_ttl_seconds: int = 600
    auth_code_resend_cooldown_seconds: int = 60
    auth_code_max_attempts: int = 5
    auth_code_max_per_hour: int = 10
    auth_session_ttl_days: int = 30
    auth_dev_log_codes: bool = False
    auth_fixed_code: str | None = None

    ai_model: str = "deepseek:deepseek-flash"
    ai_fast_model: str | None = None
    ai_fallback_model: str | None = None
    ai_vision_model: str = "dashscope:qwen3.7-flash"
    ai_prompt_version: str = "discover-v3"
    ai_agent_timeout_seconds: float = 60.0
    ai_agent_max_attempts: int = 2
    ai_agent_retry_backoff_seconds: float = 0.5
    memory_timeline_enabled: bool = False
    talk_async_audio_enabled: bool = False
    talk_sentence_audio_enabled: bool = False
    deepseek_api_key: str | None = None
    openai_api_key: str | None = None

    dashscope_api_key: str | None = None
    dashscope_workspace: str | None = None
    dashscope_region: str = "cn-beijing"
    dashscope_openai_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    dashscope_websocket_url: str | None = None
    tts_model: str = "qwen-audio-3.1-tts-flash"
    tts_voice_us: str = "Cindy_v3.1"
    tts_voice_uk: str = "Emily_v3.1"
    tts_voice_talk: str = "Emily_v3.1"
    tts_format: str = "mp3"
    tts_rate: float = 1.0
    stt_model: str = "qwen-audio-3.1-asr-flash"
    stt_timeout_seconds: float = 60.0
    talk_audio_ttl_seconds: int = 604800
    experience_debounce_seconds: float = 3.0
    experience_max_attempts: int = 3
    experience_confidence_threshold: float = 0.6
    experience_worker_interval_seconds: float = 1.0
    experience_worker_enabled: bool = True
    agent_jobs_worker_enabled: bool = True
    agent_stream_canary_percent: int = 100
    agent_jobs_worker_interval_seconds: float = 1.0
    media_root: str = "media"
    media_url_prefix: str = "/api/v1/audio"
    image_url_prefix: str = "/api/v1/images"
    image_max_bytes: int = 10 * 1024 * 1024
    image_max_dimension: int = 2048
    photo_scan_max_objects: int = 6
    photo_scan_max_select: int = 3
    rate_limit_discover_per_minute: int = 30
    rate_limit_talk_per_minute: int = 60

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @model_validator(mode="after")
    def validate_canary_percent(self) -> "Settings":
        if not 0 <= self.agent_stream_canary_percent <= 100:
            raise ValueError("AGENT_STREAM_CANARY_PERCENT must be between 0 and 100.")
        return self

    @model_validator(mode="after")
    def reject_fixed_code_in_production(self) -> "Settings":
        if self.auth_fixed_code and self.app_env.lower() in {"prod", "production"}:
            raise ValueError("AUTH_FIXED_CODE is not allowed in production.")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
