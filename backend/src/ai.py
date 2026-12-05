from config import Settings


class AINotConfigured(Exception):
    pass


def _build_model(model_id: str, settings: Settings):
    if model_id.startswith("deepseek:"):
        if not settings.deepseek_api_key:
            raise AINotConfigured
        from pydantic_ai.models.openai import OpenAIChatModel
        from pydantic_ai.providers.deepseek import DeepSeekProvider

        return OpenAIChatModel(
            model_id.split(":", 1)[1],
            provider=DeepSeekProvider(api_key=settings.deepseek_api_key),
        )
    if model_id.startswith("openai:"):
        if not settings.openai_api_key:
            raise AINotConfigured
        from pydantic_ai.models.openai import OpenAIChatModel
        from pydantic_ai.providers.openai import OpenAIProvider

        return OpenAIChatModel(
            model_id.split(":", 1)[1],
            provider=OpenAIProvider(api_key=settings.openai_api_key),
        )
    if model_id.startswith("dashscope:"):
        if not settings.dashscope_api_key:
            raise AINotConfigured
        from pydantic_ai.models.openai import OpenAIChatModel
        from pydantic_ai.profiles.openai import OpenAIModelProfile
        from pydantic_ai.providers.openai import OpenAIProvider

        return OpenAIChatModel(
            model_id.split(":", 1)[1],
            provider=OpenAIProvider(
                base_url=settings.dashscope_openai_base_url,
                api_key=settings.dashscope_api_key,
            ),
            profile=OpenAIModelProfile(
                openai_supports_strict_tool_definition=False,
                supports_json_schema_output=False,
                supports_json_object_output=False,
            ),
        )
    return model_id


def _with_fallback(settings: Settings, primary, primary_id: str):
    fallback_id = settings.ai_fallback_model
    if not fallback_id or fallback_id == primary_id:
        return primary
    try:
        fallback = _build_model(fallback_id, settings)
    except AINotConfigured:
        return primary
    from pydantic_ai.models.fallback import FallbackModel

    return FallbackModel(primary, fallback)


def build_model(settings: Settings):
    return _with_fallback(
        settings,
        _build_model(settings.ai_model, settings),
        settings.ai_model,
    )


def build_fast_model(settings: Settings):
    model_id = settings.ai_fast_model or settings.ai_model
    return _with_fallback(settings, _build_model(model_id, settings), model_id)


def build_vision_model(settings: Settings):
    return _build_model(settings.ai_vision_model, settings)


def _model_settings(model_id: str):
    if model_id.startswith("deepseek:"):
        from pydantic_ai.models.openai import OpenAIChatModelSettings

        return OpenAIChatModelSettings(thinking=False)
    return None


def build_model_settings(settings: Settings):
    return _model_settings(settings.ai_model)


def build_fast_model_settings(settings: Settings):
    return _model_settings(settings.ai_fast_model or settings.ai_model)


def build_vision_model_settings(settings: Settings):
    return None
