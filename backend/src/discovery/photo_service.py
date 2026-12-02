import logging
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from agents import AgentFailed, agent_api_error
from ai import AINotConfigured
from clock import utcnow
from config import Settings
from discovery.agent import DiscoveryAgent
from discovery.photo_agent import SPEC as PHOTO_SCAN_SPEC
from discovery.photo_agent import PhotoScanAgent
from discovery.photo_schemas import (
    PhotoObject,
    PhotoObjectOut,
    PhotoScanAddOut,
    PhotoScanOut,
)
from discovery.service import (
    build_discovery_out,
    ensure_word_content,
    get_native_language,
)
from errors import ApiError
from media import MediaStore
from memory.service import record_memories
from models import Discovery, PhotoScan
from talk.schemas import MemoryCandidate
from tts.service import WordAudioService

logger = logging.getLogger(__name__)


def _scan_out(scan: PhotoScan, settings: Settings) -> PhotoScanOut:
    payload = scan.detections_json or {}
    return PhotoScanOut(
        id=scan.id,
        width=scan.width,
        height=scan.height,
        image_url=f"{settings.image_url_prefix.rstrip('/')}/{scan.image_key}",
        objects=[PhotoObjectOut(**item) for item in payload.get("objects", [])],
        warnings=payload.get("warnings", []),
    )


def _clamp(value: float) -> float:
    return min(1.0, max(0.0, value))


def _normalize_box(raw: list[float], width: int, height: int) -> list[float] | None:
    if len(raw) != 4 or width <= 0 or height <= 0:
        return None
    values = [float(value) for value in raw]
    if max(values) > 1:
        if max(values) <= 1000:
            values = [value / 1000 for value in values]
        if max(values) > 1:
            values = [
                values[0] / width,
                values[1] / height,
                values[2] / width,
                values[3] / height,
            ]
    x1, y1, x2, y2 = values
    if x2 <= x1 or y2 <= y1:
        x2 = x1 + x2
        y2 = y1 + y2
    x1, y1, x2, y2 = _clamp(x1), _clamp(y1), _clamp(x2), _clamp(y2)
    if x2 - x1 < 0.02 or y2 - y1 < 0.02:
        return None
    return [round(x1, 4), round(y1, 4), round(x2, 4), round(y2, 4)]


def _serialize_objects(
    objects: list[PhotoObject],
    width: int,
    height: int,
    max_objects: int,
) -> tuple[list[dict], list[str]]:
    serialized: list[dict] = []
    warnings: list[str] = []
    seen: set[str] = set()
    for item in objects:
        label = " ".join(item.label_en.strip().split())
        key = label.lower()
        if not label or key in seen:
            continue
        seen.add(key)
        box = _normalize_box(item.box, width, height)
        if box is None:
            warnings.append(f"Could not place '{label}' on the photo.")
        serialized.append(
            {
                "id": str(uuid4()),
                "label_en": label,
                "label_zh": " ".join(item.label_zh.strip().split()) or label,
                "confidence": round(item.confidence, 4),
                "box": box or [],
                "reason": item.reason,
            }
        )
        if len(serialized) >= max_objects:
            break
    return serialized, warnings


async def create_photo_scan(
    session: AsyncSession,
    account_id: str,
    image_bytes: bytes,
    media_type: str,
    image_key: str,
    width: int,
    height: int,
    agent: PhotoScanAgent,
    settings: Settings,
) -> PhotoScanOut:
    native_language = await get_native_language(session, account_id)
    try:
        output = await agent.scan(
            image_bytes,
            media_type,
            native_language,
            settings.photo_scan_max_objects,
        )
    except AINotConfigured as exc:
        raise ApiError(
            "AI vision provider is not configured.",
            status_code=503,
            code="ai_not_configured",
        ) from exc
    except AgentFailed as exc:
        raise agent_api_error(exc, PHOTO_SCAN_SPEC) from exc

    objects, placement_warnings = _serialize_objects(
        output.objects,
        width,
        height,
        settings.photo_scan_max_objects,
    )
    warnings = [*output.warnings, *placement_warnings]
    scan = PhotoScan(
        account_id=account_id,
        image_key=image_key,
        width=width,
        height=height,
        detections_json={"objects": objects, "warnings": warnings},
    )
    session.add(scan)
    await session.commit()
    await session.refresh(scan)
    return _scan_out(scan, settings)


async def _get_scan(
    session: AsyncSession,
    account_id: str,
    scan_id: str,
) -> PhotoScan:
    scan = await session.scalar(
        select(PhotoScan).where(
            PhotoScan.id == scan_id,
            PhotoScan.account_id == account_id,
            PhotoScan.deleted_at.is_(None),
        )
    )
    if scan is None:
        raise ApiError("Photo scan not found.", status_code=404, code="photo_scan_not_found")
    return scan


async def add_photo_objects(
    session: AsyncSession,
    account_id: str,
    scan_id: str,
    object_ids: list[str],
    agent: DiscoveryAgent,
    settings: Settings,
    audio_service: WordAudioService,
) -> PhotoScanAddOut:
    scan = await _get_scan(session, account_id, scan_id)
    payload = scan.detections_json or {}
    objects = {item.get("id"): item for item in payload.get("objects", [])}

    unique_ids = list(dict.fromkeys(object_ids))
    if len(unique_ids) > settings.photo_scan_max_select:
        raise ApiError(
            f"Select at most {settings.photo_scan_max_select} objects.",
            code="too_many_objects",
        )
    missing = [object_id for object_id in unique_ids if object_id not in objects]
    if missing:
        raise ApiError(
            "Photo object not found.",
            status_code=404,
            code="photo_object_not_found",
        )

    existing = list(
        await session.scalars(
            select(Discovery).where(
                Discovery.account_id == account_id,
                Discovery.photo_scan_id == scan.id,
                Discovery.photo_object_id.in_(unique_ids),
                Discovery.deleted_at.is_(None),
            )
        )
    )
    by_object = {row.photo_object_id: row for row in existing if row.photo_object_id}

    native_language = await get_native_language(session, account_id)
    for object_id in unique_ids:
        if object_id in by_object:
            continue
        item = objects[object_id]
        label = item["label_en"]
        word, _ = await ensure_word_content(
            session,
            label,
            native_language,
            settings,
            agent,
            context=None,
        )
        discovery = Discovery(
            account_id=account_id,
            input_type="image",
            input_text=None,
            context=None,
            image_key=scan.image_key,
            photo_scan_id=scan.id,
            photo_object_id=object_id,
            input_language=None,
            focus_kind="word",
            word_id=word.id,
            status="ready",
            warnings_json=None,
        )
        session.add(discovery)
        await session.flush()
        try:
            await record_memories(
                session,
                account_id,
                [
                    MemoryCandidate(
                        kind="word",
                        text=word.label_en,
                        confidence=0.9,
                        importance=0.6,
                    )
                ],
                source_type="discovery",
                source_id=discovery.id,
            )
        except Exception:
            logger.warning("Word memory update failed for photo scan")
        by_object[object_id] = discovery

    await session.commit()

    items = [
        await build_discovery_out(session, by_object[object_id], settings, audio_service)
        for object_id in unique_ids
    ]
    return PhotoScanAddOut(items=items)


async def delete_photo_scan(
    session: AsyncSession,
    account_id: str,
    scan_id: str,
    store: MediaStore,
) -> None:
    scan = await _get_scan(session, account_id, scan_id)
    used = await session.scalar(
        select(Discovery.id)
        .where(
            Discovery.photo_scan_id == scan.id,
            Discovery.deleted_at.is_(None),
        )
        .limit(1)
    )
    if used is not None:
        raise ApiError(
            "This photo is already used by timeline cards.",
            status_code=409,
            code="photo_scan_in_use",
        )
    await store.delete(scan.image_key)
    scan.deleted_at = utcnow()
    await session.commit()
