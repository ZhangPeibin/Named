import asyncio
import logging
import re
from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from agents import agent_api_error
from ai import AINotConfigured
from clock import utcnow
from config import Settings
from discovery.agent import SPEC as DISCOVERY_SPEC
from discovery.agent import AgentFailed, DiscoveryAgent, DiscoveryStreamAgent
from discovery.schemas import (
    CandidateOut,
    DiscoveryAgentOutput,
    DiscoveryOut,
    FocusRequest,
    ScenePayload,
    TalkWordSave,
    WordListItem,
    WordOut,
    WordPayload,
    WordProgressOut,
    WordSaveOut,
    WordSense,
    WordsResponse,
    WordsStats,
)
from discovery.word_card_agent import SPEC as WORD_CARD_SPEC
from discovery.word_card_agent import WORD_CARD_PROMPT_VERSION, WordCardAgent
from discovery.word_lookup_agent import SPEC as WORD_LOOKUP_SPEC
from discovery.word_lookup_agent import AgentFailed as WordLookupFailed
from discovery.word_lookup_agent import WordLookupAgent
from errors import ApiError
from media import MediaStore
from memory.layer import SignalMemoryWrite, get_memory_layer
from models import (
    Conversation,
    Discovery,
    DiscoveryCandidate,
    PhotoScan,
    SoulProfile,
    Word,
    WordAttempt,
    WordContent,
    WordProgress,
)
from tts.schemas import SpeechAudioOut
from tts.service import WordAudioService

logger = logging.getLogger(__name__)


_SINGLE_WORD_RE = re.compile(r"^[A-Za-z][A-Za-z'\-]{0,39}$")


def normalize_label(label: str) -> str:
    return " ".join(label.strip().split())


def canonical_key(label: str) -> str:
    return normalize_label(label).lower()


async def _native_language(session: AsyncSession, account_id: str) -> str:
    profile = await session.get(SoulProfile, account_id)
    if profile is None:
        raise ApiError("Soul not found.", status_code=404, code="soul_not_found")
    return profile.native_language


async def _record_word_memory(
    session: AsyncSession,
    account_id: str,
    word: Word,
    discovery_id: str,
) -> None:
    try:
        await get_memory_layer().write_memory(
            session,
            account_id,
            SignalMemoryWrite(
                kind="word",
                text=word.label_en,
                confidence=0.9,
                importance=0.6,
            ),
            source_type="discovery",
            source_id=discovery_id,
        )
    except Exception:
        logger.warning("Word memory update failed")


async def _get_discovery(session: AsyncSession, account_id: str, discovery_id: str) -> Discovery:
    discovery = await session.scalar(
        select(Discovery).where(
            Discovery.id == discovery_id,
            Discovery.account_id == account_id,
            Discovery.deleted_at.is_(None),
        )
    )
    if discovery is None:
        raise ApiError("Discovery not found.", status_code=404, code="discovery_not_found")
    return discovery


async def _get_candidates(session: AsyncSession, discovery_id: str) -> list[DiscoveryCandidate]:
    rows = await session.scalars(
        select(DiscoveryCandidate)
        .where(DiscoveryCandidate.discovery_id == discovery_id)
        .order_by(DiscoveryCandidate.created_at)
    )
    return list(rows)


async def _latest_word_content(
    session: AsyncSession,
    word_id: str,
    native_language: str,
    settings: Settings,
    level: str = "full",
    prompt_version: str | None = None,
) -> WordContent | None:
    return await session.scalar(
        select(WordContent)
        .where(
            WordContent.word_id == word_id,
            WordContent.native_language == native_language,
            WordContent.model == settings.ai_model,
            WordContent.prompt_version == (prompt_version or settings.ai_prompt_version),
            WordContent.content_level == level,
        )
        .order_by(WordContent.created_at.desc())
        .limit(1)
    )


async def _latest_word_content_any(
    session: AsyncSession,
    word_id: str,
    native_language: str,
    level: str = "full",
) -> WordContent | None:
    return await session.scalar(
        select(WordContent)
        .where(
            WordContent.word_id == word_id,
            WordContent.native_language == native_language,
            WordContent.content_level == level,
        )
        .order_by(WordContent.created_at.desc())
        .limit(1)
    )


async def _get_or_create_word_content(
    session: AsyncSession,
    label: str,
    payload: WordPayload | None,
    native_language: str,
    settings: Settings,
    agent: DiscoveryAgent,
    context: str | None,
    confirmed_label: str | None = None,
) -> tuple[Word, WordPayload]:
    normalized = normalize_label(label)
    key = canonical_key(normalized)

    word = await session.scalar(select(Word).where(Word.canonical_key == key))
    if word is None:
        word = Word(canonical_key=key, label_en=normalized)
        session.add(word)
        await session.flush()

    cached = await _latest_word_content(session, word.id, native_language, settings)
    if cached is not None:
        return word, WordPayload.model_validate(cached.payload_json)

    if payload is None:
        try:
            output = await agent.analyze(
                normalized,
                native_language,
                context=context,
                confirmed_label=confirmed_label or normalized,
            )
        except AINotConfigured as exc:
            raise ApiError(
                "AI provider is not configured.",
                status_code=503,
                code="ai_not_configured",
            ) from exc
        except AgentFailed as exc:
            raise agent_api_error(exc, DISCOVERY_SPEC) from exc
        if output.word is None:
            raise ApiError(
                "The discovery agent returned no word content.",
                status_code=502,
                code="agent_invalid_output",
            )
        payload = output.word

    if confirmed_label is not None:
        payload = payload.model_copy(update={"spelling": normalize_label(confirmed_label)})

    content = WordContent(
        word_id=word.id,
        native_language=native_language,
        payload_json=payload.model_dump(mode="json"),
        content_level="full",
        source="ai",
        model=settings.ai_model,
        prompt_version=settings.ai_prompt_version,
    )
    session.add(content)
    await session.flush()
    return word, payload


async def ensure_word_content(
    session: AsyncSession,
    label: str,
    native_language: str,
    settings: Settings,
    agent: DiscoveryAgent,
    context: str | None = None,
) -> tuple[Word, WordPayload]:
    return await _get_or_create_word_content(
        session,
        label,
        None,
        native_language,
        settings,
        agent,
        context,
        confirmed_label=label,
    )


async def get_native_language(session: AsyncSession, account_id: str) -> str:
    return await _native_language(session, account_id)


async def _get_or_create_word_card(
    session: AsyncSession,
    label: str,
    native_language: str,
    settings: Settings,
    agent: WordCardAgent,
) -> tuple[Word, WordPayload]:
    normalized = normalize_label(label)
    key = canonical_key(normalized)
    word = await session.scalar(select(Word).where(Word.canonical_key == key))
    if word is None:
        word = Word(canonical_key=key, label_en=normalized)
        session.add(word)
        await session.flush()

    cached = await _latest_word_content(
        session,
        word.id,
        native_language,
        settings,
        level="card",
        prompt_version=WORD_CARD_PROMPT_VERSION,
    )
    if cached is not None:
        return word, WordPayload.model_validate(cached.payload_json)

    try:
        payload = await agent.generate(
            word=normalized,
            native_language=native_language,
        )
    except AINotConfigured as exc:
        raise ApiError(
            "AI provider is not configured.",
            status_code=503,
            code="ai_not_configured",
        ) from exc
    except AgentFailed as exc:
        raise agent_api_error(exc, WORD_CARD_SPEC) from exc

    payload = payload.model_copy(update={"spelling": normalized})
    session.add(
        WordContent(
            word_id=word.id,
            native_language=native_language,
            payload_json=payload.model_dump(mode="json"),
            content_level="card",
            source="ai",
            model=settings.ai_model,
            prompt_version=WORD_CARD_PROMPT_VERSION,
        )
    )
    await session.flush()
    return word, payload


async def _word_out(
    session: AsyncSession,
    account_id: str,
    word: Word,
    payload: WordPayload,
    level: str,
    audio_service: WordAudioService,
) -> WordOut:
    audio = await audio_service.for_word(session, word, cached_only=True)
    saved = await _word_is_saved(session, account_id, word.id)
    await session.commit()
    return WordOut(
        id=word.id,
        label_en=word.label_en,
        content=payload,
        content_level="full" if level == "full" else "card",
        audio=audio,
        saved=saved,
    )


async def _content_for_label(
    session: AsyncSession,
    label: str,
    native_language: str,
    settings: Settings,
    level: str,
) -> tuple[Word, WordPayload] | None:
    word = await session.scalar(
        select(Word).where(Word.canonical_key == canonical_key(normalize_label(label)))
    )
    if word is None:
        return None
    if level == "full":
        content = await _latest_word_content(
            session, word.id, native_language, settings, level="full"
        )
    else:
        content = await _latest_word_content(
            session,
            word.id,
            native_language,
            settings,
            level="card",
            prompt_version=WORD_CARD_PROMPT_VERSION,
        )
    if content is None:
        return None
    return word, WordPayload.model_validate(content.payload_json)


async def _discovery_out(
    session: AsyncSession,
    discovery: Discovery,
    settings: Settings,
    audio_service: WordAudioService,
    *,
    cached_audio_only: bool = True,
) -> DiscoveryOut:
    candidates = await _get_candidates(session, discovery.id)
    word: WordPayload | None = None
    scene: ScenePayload | None = None
    audio = None
    scene_audio = None
    if discovery.word_id is not None:
        native_language = await _native_language(session, discovery.account_id)
        content = await _latest_word_content(session, discovery.word_id, native_language, settings)
        if content is not None:
            word = WordPayload.model_validate(content.payload_json)

        word_row = await session.get(Word, discovery.word_id)
        if word_row is not None:
            audio = await audio_service.for_word(session, word_row, cached_only=cached_audio_only)

    if discovery.scene_payload_json is not None:
        scene = ScenePayload.model_validate(discovery.scene_payload_json)
    if discovery.scene_audio_key:
        scene_audio = SpeechAudioOut(
            url=f"{settings.media_url_prefix.rstrip('/')}/{discovery.scene_audio_key}",
            status="ready",
        )

    status = discovery.status
    if status not in {"needs_confirmation", "ready"}:
        status = "needs_confirmation"

    return DiscoveryOut(
        id=discovery.id,
        input_type=discovery.input_type,
        input_text=discovery.input_text,
        context=discovery.context,
        image_url=(
            f"{settings.image_url_prefix.rstrip('/')}/{discovery.image_key}"
            if discovery.image_key
            else None
        ),
        input_language=discovery.input_language,
        status=status,
        focus_kind=discovery.focus_kind,
        word_id=discovery.word_id,
        candidates=[CandidateOut.model_validate(row) for row in candidates],
        word=word,
        scene=scene,
        audio=audio,
        scene_audio=scene_audio,
        needs_confirmation=status == "needs_confirmation",
        warnings=discovery.warnings_json or [],
    )


async def build_discovery_out(
    session: AsyncSession,
    discovery: Discovery,
    settings: Settings,
    audio_service: WordAudioService,
    *,
    cached_audio_only: bool = True,
) -> DiscoveryOut:
    return await _discovery_out(
        session,
        discovery,
        settings,
        audio_service,
        cached_audio_only=cached_audio_only,
    )


async def _cached_word_discovery(
    session: AsyncSession,
    account_id: str,
    text: str,
    context: str | None,
    image_key: str | None,
    settings: Settings,
    audio_service: WordAudioService,
) -> DiscoveryOut | None:
    if image_key is not None or not _SINGLE_WORD_RE.match(text):
        return None
    word = await session.scalar(select(Word).where(Word.canonical_key == canonical_key(text)))
    if word is None:
        return None
    native_language = await _native_language(session, account_id)
    content = await _latest_word_content(session, word.id, native_language, settings)
    if content is None:
        return None

    discovery = Discovery(
        account_id=account_id,
        input_type="text",
        input_text=text,
        context=context,
        image_key=None,
        input_language="en",
        focus_kind="word",
        status="ready",
        warnings_json=[],
        scene_payload_json=None,
        word_id=word.id,
    )
    session.add(discovery)
    await session.flush()
    await _record_word_memory(session, account_id, word, discovery.id)
    await session.commit()
    logger.info("discovery cache hit word=%s native_language=%s", word.label_en, native_language)
    return await _discovery_out(session, discovery, settings, audio_service, cached_audio_only=True)


async def create_discovery(
    session: AsyncSession,
    account_id: str,
    text: str | None,
    context: str | None,
    image: bytes | None,
    image_media_type: str | None,
    image_key: str | None,
    agent: DiscoveryAgent,
    settings: Settings,
    audio_service: WordAudioService,
    precomputed: DiscoveryAgentOutput | None = None,
) -> DiscoveryOut:
    normalized_text = (text or "").strip()
    if not normalized_text and image is None:
        raise ApiError("text or image is required.", code="input_required")

    if precomputed is None and image is None and normalized_text:
        recent = await session.scalar(
            select(Discovery)
            .where(
                Discovery.account_id == account_id,
                Discovery.input_type == "text",
                Discovery.input_text == normalized_text,
                Discovery.context == context,
                Discovery.deleted_at.is_(None),
                Discovery.created_at >= utcnow() - timedelta(seconds=60),
            )
            .order_by(Discovery.created_at.desc())
            .limit(1)
        )
        if recent is not None:
            return await _discovery_out(session, recent, settings, audio_service)

        cached = await _cached_word_discovery(
            session,
            account_id,
            normalized_text,
            context,
            image_key,
            settings,
            audio_service,
        )
        if cached is not None:
            return cached

    native_language = await _native_language(session, account_id)

    if precomputed is not None:
        output = precomputed
    else:
        try:
            output = await agent.analyze(
                normalized_text,
                native_language,
                context=context,
                image=image,
                image_media_type=image_media_type,
            )
        except AINotConfigured as exc:
            raise ApiError(
                "AI provider is not configured.",
                status_code=503,
                code="ai_not_configured",
            ) from exc
        except AgentFailed as exc:
            raise agent_api_error(exc, DISCOVERY_SPEC) from exc

    scene_payload = output.scene if output.focus.kind == "scene" else None
    discovery = Discovery(
        account_id=account_id,
        input_type="image" if image is not None else "text",
        input_text=normalized_text or None,
        context=context,
        image_key=image_key,
        input_language=output.input_language,
        focus_kind=output.focus.kind,
        status="ready",
        warnings_json=output.warnings,
        scene_payload_json=(
            scene_payload.model_dump(mode="json") if scene_payload is not None else None
        ),
    )
    session.add(discovery)
    await session.flush()

    if output.focus.kind == "word":
        word, _ = await _get_or_create_word_content(
            session,
            output.focus.label_en,
            output.word,
            native_language,
            settings,
            agent,
            context,
            confirmed_label=output.focus.label_en,
        )
        discovery.word_id = word.id
        await _record_word_memory(session, account_id, word, discovery.id)
    await session.commit()
    return await _discovery_out(session, discovery, settings, audio_service)


async def stream_text_discovery(
    session: AsyncSession,
    account_id: str,
    text: str,
    context: str | None,
    stream_agent: DiscoveryStreamAgent,
    agent: DiscoveryAgent,
    settings: Settings,
    audio_service: WordAudioService,
) -> AsyncIterator[tuple[str, dict[str, Any]]]:
    normalized_text = text.strip()
    if not normalized_text:
        raise ApiError("text is required.", code="input_required")

    native_language = await _native_language(session, account_id)

    recent = await session.scalar(
        select(Discovery)
        .where(
            Discovery.account_id == account_id,
            Discovery.input_type == "text",
            Discovery.input_text == normalized_text,
            Discovery.context == context,
            Discovery.deleted_at.is_(None),
            Discovery.created_at >= utcnow() - timedelta(seconds=60),
        )
        .order_by(Discovery.created_at.desc())
        .limit(1)
    )
    if recent is not None:
        discovery = await _discovery_out(
            session,
            recent,
            settings,
            audio_service,
        )
        yield "final", discovery.model_dump(mode="json")
        yield "done", {}
        return

    cached = await _cached_word_discovery(
        session,
        account_id,
        normalized_text,
        context,
        None,
        settings,
        audio_service,
    )
    if cached is not None:
        yield "final", cached.model_dump(mode="json")
        yield "done", {}
        return

    yield "meta", {"input_text": normalized_text}

    queue: asyncio.Queue[tuple[str, dict[str, Any]] | None] = asyncio.Queue()
    sent_focus = False
    sent_card = False

    async def on_partial(partial: DiscoveryAgentOutput) -> None:
        nonlocal sent_focus, sent_card
        focus = getattr(partial, "focus", None)
        if (
            focus is not None
            and getattr(focus, "kind", None)
            and getattr(focus, "label_en", None)
            and not sent_focus
        ):
            sent_focus = True
            await queue.put(
                (
                    "focus",
                    {
                        "kind": focus.kind,
                        "label_en": focus.label_en,
                        "label_zh": focus.label_zh,
                        "confidence": focus.confidence,
                    },
                )
            )
        if sent_card:
            return
        word = getattr(partial, "word", None)
        scene = getattr(partial, "scene", None)
        if word is not None and getattr(word, "spelling", None):
            sent_card = True
            await queue.put(("word", word.model_dump(mode="json")))
        elif scene is not None and getattr(scene, "natural_english", None):
            sent_card = True
            await queue.put(("scene", scene.model_dump(mode="json")))

    async def run() -> DiscoveryAgentOutput:
        try:
            return await stream_agent.analyze_stream(
                normalized_text,
                native_language,
                context=context,
                emit=on_partial,
            )
        finally:
            await queue.put(None)

    task = asyncio.create_task(run())
    try:
        while True:
            item = await queue.get()
            if item is None:
                break
            yield item
        output = await task
    except AINotConfigured:
        yield (
            "error",
            {
                "code": "ai_not_configured",
                "message": "AI provider is not configured.",
            },
        )
        return
    except AgentFailed as exc:
        error = agent_api_error(exc, DISCOVERY_SPEC)
        yield "error", {"code": error.code, "message": error.message}
        return
    except asyncio.CancelledError:
        task.cancel()
        raise
    except Exception:
        logger.warning("Discovery stream failed")
        yield (
            "error",
            {
                "code": "stream_failed",
                "message": "The discovery stream failed.",
            },
        )
        return
    finally:
        if not task.done():
            task.cancel()

    discovery = await create_discovery(
        session,
        account_id,
        normalized_text,
        context,
        None,
        None,
        None,
        agent,
        settings,
        audio_service,
        precomputed=output,
    )
    yield "final", discovery.model_dump(mode="json")
    yield "done", {}


async def focus_discovery(
    session: AsyncSession,
    account_id: str,
    discovery_id: str,
    payload: FocusRequest,
    agent: DiscoveryAgent,
    settings: Settings,
    audio_service: WordAudioService,
) -> DiscoveryOut:
    discovery = await _get_discovery(session, account_id, discovery_id)
    if discovery.status == "ready":
        return await _discovery_out(session, discovery, settings, audio_service)

    candidates = await _get_candidates(session, discovery.id)

    if payload.whole_scene:
        discovery.focus_kind = "scene"
        discovery.word_id = None
        discovery.status = "ready"
        for row in candidates:
            row.selected = False
        await session.commit()
        return await _discovery_out(session, discovery, settings, audio_service)

    selected: DiscoveryCandidate | None = None
    if payload.candidate_id is not None:
        selected = next((row for row in candidates if row.id == payload.candidate_id), None)
        if selected is None:
            raise ApiError(
                "Discovery candidate not found.",
                status_code=404,
                code="candidate_not_found",
            )
        label = selected.label_en
    else:
        label = normalize_label(payload.label_en or "")
        if not label:
            raise ApiError("label_en is required.", code="label_required")
        selected = next(
            (row for row in candidates if canonical_key(row.label_en) == canonical_key(label)),
            None,
        )
        if selected is None:
            selected = DiscoveryCandidate(
                discovery_id=discovery.id,
                label_en=label,
                label_zh=label,
                confidence=1.0,
                reason="Learner adjusted the English name.",
                provider="user",
            )
            session.add(selected)
            candidates.append(selected)
            await session.flush()

    native_language = await _native_language(session, account_id)
    word, _ = await _get_or_create_word_content(
        session,
        label,
        None,
        native_language,
        settings,
        agent,
        discovery.context,
        confirmed_label=label,
    )

    for row in candidates:
        row.selected = row.id == selected.id
    discovery.focus_kind = "word"
    discovery.word_id = word.id
    discovery.status = "ready"
    await session.commit()
    return await _discovery_out(session, discovery, settings, audio_service)


async def get_discovery(
    session: AsyncSession,
    account_id: str,
    discovery_id: str,
    settings: Settings,
    audio_service: WordAudioService,
) -> DiscoveryOut:
    discovery = await _get_discovery(session, account_id, discovery_id)
    return await _discovery_out(session, discovery, settings, audio_service)


async def _word_is_saved(session: AsyncSession, account_id: str, word_id: str) -> bool:
    linked = await session.scalar(
        select(Discovery.id)
        .where(
            Discovery.account_id == account_id,
            Discovery.word_id == word_id,
            Discovery.focus_kind == "word",
            Discovery.deleted_at.is_(None),
        )
        .limit(1)
    )
    return linked is not None


async def _ensure_word_discovery(
    session: AsyncSession,
    account_id: str,
    word: Word,
    *,
    input_type: str,
    input_text: str | None,
) -> bool:
    if await _word_is_saved(session, account_id, word.id):
        return False
    native_language = await _native_language(session, account_id)
    session.add(
        Discovery(
            account_id=account_id,
            input_type=input_type,
            input_text=input_text,
            input_language=native_language,
            focus_kind="word",
            word_id=word.id,
            status="ready",
        )
    )
    return True


async def get_word(
    session: AsyncSession,
    account_id: str,
    word_id: str,
    settings: Settings,
    audio_service: WordAudioService,
) -> WordOut:
    word = await session.get(Word, word_id)
    if word is None:
        raise ApiError("Word not found.", status_code=404, code="word_not_found")

    native_language = await _native_language(session, account_id)
    content = await _latest_word_content(session, word.id, native_language, settings)
    if content is None:
        content = await _latest_word_content_any(session, word.id, native_language)
    audio = await audio_service.for_word(session, word)
    return WordOut(
        id=word.id,
        label_en=word.label_en,
        content=WordPayload.model_validate(content.payload_json) if content else None,
        content_level="full",
        audio=audio,
        saved=await _word_is_saved(session, account_id, word.id),
    )


async def lookup_word(
    session: AsyncSession,
    account_id: str,
    text: str,
    settings: Settings,
    audio_service: WordAudioService,
    lookup_agent: WordLookupAgent,
    content_agent: DiscoveryAgent,
    card_agent: WordCardAgent,
    level: str = "full",
) -> WordOut:
    native_language = await _native_language(session, account_id)
    selected = normalize_label(text)
    if not selected:
        raise ApiError("Word is empty.", code="word_empty")
    is_cjk = any("\u4e00" <= char <= "\u9fff" for char in selected)

    if level == "full":
        label = selected
        if is_cjk:
            try:
                label = await lookup_agent.resolve(
                    text=selected,
                    native_language=native_language,
                )
            except WordLookupFailed as exc:
                raise agent_api_error(exc, WORD_LOOKUP_SPEC) from exc
            label = normalize_label(label)
        if not label:
            raise ApiError(
                "No English word was found.",
                status_code=422,
                code="word_not_resolved",
            )

        word, payload = await _get_or_create_word_content(
            session,
            label,
            None,
            native_language,
            settings,
            content_agent,
            context=None,
            confirmed_label=label,
        )
        audio = await audio_service.for_word(session, word)
        saved = await _word_is_saved(session, account_id, word.id)
        await session.commit()
        return WordOut(
            id=word.id,
            label_en=word.label_en,
            content=payload,
            content_level="full",
            audio=audio,
            saved=saved,
        )

    async def existing(label: str) -> WordOut | None:
        for content_level in ("full", "card"):
            found = await _content_for_label(
                session,
                label,
                native_language,
                settings,
                content_level,
            )
            if found is not None:
                word, payload = found
                return await _word_out(
                    session,
                    account_id,
                    word,
                    payload,
                    content_level,
                    audio_service,
                )
        return None

    if is_cjk:
        try:
            resolved = await lookup_agent.resolve(
                text=selected,
                native_language=native_language,
            )
        except WordLookupFailed as exc:
            raise agent_api_error(exc, WORD_LOOKUP_SPEC) from exc
        label = normalize_label(resolved) or selected
        if not label:
            raise ApiError(
                "No English word was found.",
                status_code=422,
                code="word_not_resolved",
            )
        existing_out = await existing(label)
        if existing_out is not None:
            return existing_out
    else:
        existing_out = await existing(selected)
        if existing_out is not None:
            return existing_out

        label = selected
        try:
            resolved = await lookup_agent.resolve(
                text=selected,
                native_language=native_language,
            )
            resolved = normalize_label(resolved)
            if resolved:
                label = resolved
        except WordLookupFailed:
            # A failed base-form resolution must not block a usable card.
            label = selected

        if label != selected:
            existing_out = await existing(label)
            if existing_out is not None:
                return existing_out

    word, payload = await _get_or_create_word_card(
        session,
        label,
        native_language,
        settings,
        card_agent,
    )
    return await _word_out(
        session,
        account_id,
        word,
        payload,
        "card",
        audio_service,
    )


_detail_locks: dict[tuple[int, str, str], asyncio.Lock] = {}


def _detail_lock(word_id: str, native_language: str) -> asyncio.Lock:
    key = (id(asyncio.get_running_loop()), word_id, native_language)
    lock = _detail_locks.get(key)
    if lock is None:
        lock = asyncio.Lock()
        _detail_locks[key] = lock
    return lock


async def get_word_details(
    session: AsyncSession,
    account_id: str,
    word_id: str,
    settings: Settings,
    audio_service: WordAudioService,
    agent: DiscoveryAgent,
) -> WordOut:
    word = await session.get(Word, word_id)
    if word is None:
        raise ApiError("Word not found.", status_code=404, code="word_not_found")

    native_language = await _native_language(session, account_id)

    async def full_out() -> WordOut | None:
        content = await _latest_word_content(
            session, word.id, native_language, settings, level="full"
        )
        if content is None:
            return None
        return await _word_out(
            session,
            account_id,
            word,
            WordPayload.model_validate(content.payload_json),
            "full",
            audio_service,
        )

    existing = await full_out()
    if existing is not None:
        return existing

    async with _detail_lock(word.id, native_language):
        existing = await full_out()
        if existing is not None:
            return existing

        _, payload = await _get_or_create_word_content(
            session,
            word.label_en,
            None,
            native_language,
            settings,
            agent,
            context=None,
            confirmed_label=word.label_en,
        )
        return await _word_out(
            session,
            account_id,
            word,
            payload,
            "full",
            audio_service,
        )


async def delete_discovery(
    session: AsyncSession,
    account_id: str,
    discovery_id: str,
    store: MediaStore,
) -> None:
    discovery = await _get_discovery(session, account_id, discovery_id)
    if discovery.image_key and discovery.photo_scan_id is None:
        await store.delete(discovery.image_key)
    if discovery.photo_scan_id is not None:
        remaining = await session.scalar(
            select(Discovery.id)
            .where(
                Discovery.photo_scan_id == discovery.photo_scan_id,
                Discovery.id != discovery.id,
                Discovery.deleted_at.is_(None),
            )
            .limit(1)
        )
        if remaining is None:
            scan = await session.get(PhotoScan, discovery.photo_scan_id)
            if scan is not None and scan.deleted_at is None:
                await store.delete(scan.image_key)
                scan.deleted_at = utcnow()
    discovery.deleted_at = utcnow()
    await session.commit()


def _week_start(now):
    return (now - timedelta(days=now.weekday())).replace(hour=0, minute=0, second=0, microsecond=0)


def _word_status(progress: WordProgress | None, now) -> str:
    if progress is not None and progress.self_known_at is not None:
        return "known"
    if (
        progress is not None
        and progress.last_attempt_at is not None
        and progress.last_attempt_at >= now - timedelta(days=7)
    ):
        return "attempted"
    return "needs_review"


def _progress_out(word_id: str, progress: WordProgress, now) -> WordProgressOut:
    return WordProgressOut(
        word_id=word_id,
        status=_word_status(progress, now),
        attempt_count=progress.attempt_count,
        last_attempt_at=progress.last_attempt_at,
        used_count=progress.used_count,
        last_used_at=progress.last_used_at,
    )


async def _owned_word(session: AsyncSession, account_id: str, word_id: str) -> Word:
    word = await session.get(Word, word_id)
    linked = await session.scalar(
        select(Discovery.id)
        .where(
            Discovery.account_id == account_id,
            Discovery.word_id == word_id,
            Discovery.deleted_at.is_(None),
        )
        .limit(1)
    )
    if word is None or linked is None:
        raise ApiError("Word not found.", status_code=404, code="word_not_found")
    return word


async def _get_or_create_progress(
    session: AsyncSession, account_id: str, word_id: str
) -> WordProgress:
    progress = await session.scalar(
        select(WordProgress).where(
            WordProgress.account_id == account_id,
            WordProgress.word_id == word_id,
        )
    )
    if progress is None:
        progress = WordProgress(account_id=account_id, word_id=word_id)
        session.add(progress)
        await session.flush()
    return progress


async def get_words(
    session: AsyncSession,
    account_id: str,
    settings: Settings,
    audio_service: WordAudioService,
) -> WordsResponse:
    native_language = await _native_language(session, account_id)
    now = utcnow()
    week_start = _week_start(now)

    rows = (
        await session.execute(
            select(
                Word,
                func.count(Discovery.id),
                func.min(Discovery.created_at),
                func.max(Discovery.created_at),
            )
            .join(Discovery, Discovery.word_id == Word.id)
            .where(
                Discovery.account_id == account_id,
                Discovery.deleted_at.is_(None),
                Discovery.status == "ready",
                Discovery.focus_kind == "word",
            )
            .group_by(Word.id)
            .order_by(func.max(Discovery.created_at).desc())
        )
    ).all()

    word_ids = [row[0].id for row in rows]
    content_by_word: dict[str, WordContent] = {}
    progress_by_word: dict[str, WordProgress] = {}
    if word_ids:
        contents = await session.scalars(
            select(WordContent)
            .where(
                WordContent.word_id.in_(word_ids),
                WordContent.native_language == native_language,
                WordContent.content_level == "full",
            )
            .order_by(WordContent.created_at.desc())
        )
        for content in contents:
            content_by_word.setdefault(content.word_id, content)

        progress_rows = await session.scalars(
            select(WordProgress).where(
                WordProgress.account_id == account_id,
                WordProgress.word_id.in_(word_ids),
            )
        )
        progress_by_word = {progress.word_id: progress for progress in progress_rows}

    used_in_talk = await session.scalar(
        select(func.count(func.distinct(Conversation.focus_id))).where(
            Conversation.account_id == account_id,
            Conversation.focus_type == "word",
            Conversation.started_at >= week_start,
        )
    )

    items: list[WordListItem] = []
    for word, discovery_count, first_seen_at, last_seen_at in rows:
        content = content_by_word.get(word.id)
        progress = progress_by_word.get(word.id)
        items.append(
            WordListItem(
                id=word.id,
                label_en=word.label_en,
                content=(
                    WordPayload.model_validate(content.payload_json)
                    if content is not None
                    else None
                ),
                audio=await audio_service.for_word(session, word),
                discovery_count=discovery_count,
                first_seen_at=first_seen_at,
                last_seen_at=last_seen_at,
                status=_word_status(progress, now),
                attempt_count=progress.attempt_count if progress is not None else 0,
                last_attempt_at=(progress.last_attempt_at if progress is not None else None),
                used_count=progress.used_count if progress is not None else 0,
                last_used_at=(progress.last_used_at if progress is not None else None),
            )
        )

    status_rank = {"needs_review": 0, "attempted": 1, "known": 2}
    items.sort(key=lambda item: (status_rank[item.status], -item.last_seen_at.timestamp()))
    new_this_week = sum(1 for item in items if item.first_seen_at >= week_start)

    return WordsResponse(
        stats=WordsStats(
            total=len(items),
            new_this_week=new_this_week,
            used_in_talk_this_week=used_in_talk or 0,
        ),
        words=items,
    )


async def set_word_known(
    session: AsyncSession,
    account_id: str,
    word_id: str,
    known: bool,
) -> WordProgressOut:
    await _owned_word(session, account_id, word_id)
    progress = await _get_or_create_progress(session, account_id, word_id)
    progress.self_known_at = utcnow() if known else None
    await session.commit()
    return _progress_out(word_id, progress, utcnow())


async def mark_word_attempted(
    session: AsyncSession,
    account_id: str,
    word_id: str,
    attempted_text: str,
) -> WordProgressOut:
    await _owned_word(session, account_id, word_id)
    progress = await _get_or_create_progress(session, account_id, word_id)
    progress.attempt_count += 1
    progress.last_attempt_at = utcnow()
    session.add(
        WordAttempt(
            account_id=account_id,
            word_id=word_id,
            text=attempted_text,
        )
    )
    await session.commit()
    return _progress_out(word_id, progress, utcnow())


async def save_word(
    session: AsyncSession,
    account_id: str,
    word_id: str,
) -> WordSaveOut:
    word = await session.get(Word, word_id)
    if word is None:
        raise ApiError("Word not found.", status_code=404, code="word_not_found")

    created = await _ensure_word_discovery(
        session,
        account_id,
        word,
        input_type="lookup",
        input_text=word.label_en,
    )
    await session.commit()
    return WordSaveOut(word_id=word.id, label=word.label_en, created=created)


async def save_talk_word(
    session: AsyncSession,
    account_id: str,
    payload: TalkWordSave,
) -> WordSaveOut:
    label = normalize_label(payload.label)
    if not label:
        raise ApiError("Word label is required.", status_code=400, code="word_label_required")
    key = canonical_key(label)
    word = await session.scalar(select(Word).where(Word.canonical_key == key))
    if word is None:
        word = Word(canonical_key=key, label_en=label)
        session.add(word)
        await session.flush()

    created = await _ensure_word_discovery(
        session,
        account_id,
        word,
        input_type="talk",
        input_text=label,
    )
    native_language = await _native_language(session, account_id)

    content = await session.scalar(
        select(WordContent)
        .where(
            WordContent.word_id == word.id,
            WordContent.native_language == native_language,
            WordContent.content_level == "full",
        )
        .order_by(WordContent.created_at.desc())
        .limit(1)
    )
    if content is None:
        word_payload = WordPayload(
            spelling=label,
            ipa={
                "us": payload.ipa,
                "uk": payload.ipa,
            }
            if payload.ipa
            else {},
            pos=[payload.part_of_speech] if payload.part_of_speech else [],
            senses=[
                WordSense(
                    definition_en=payload.meaning_zh,
                    definition_zh=payload.meaning_zh,
                    example_en=payload.example_en or label,
                    example_zh=payload.meaning_zh,
                )
            ],
            grammar=payload.grammar or "",
        )
        session.add(
            WordContent(
                word_id=word.id,
                native_language=native_language,
                payload_json=word_payload.model_dump(mode="json"),
                content_level="full",
                source="talk",
                model="talk-annotation",
                prompt_version="v1",
            )
        )

    await session.commit()
    return WordSaveOut(word_id=word.id, label=word.label_en, created=created)
