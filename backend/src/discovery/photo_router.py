from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, File, Response, UploadFile, status

from auth.router import CurrentAuthDep, SessionDep, SettingsDep
from discovery.agent import DiscoveryAgent, get_discovery_agent
from discovery.photo_agent import PhotoScanAgent, get_photo_scan_agent
from discovery.photo_schemas import (
    PhotoScanAddOut,
    PhotoScanAddRequest,
    PhotoScanOut,
)
from discovery.photo_service import (
    add_photo_objects,
    create_photo_scan,
    delete_photo_scan,
)
from errors import ApiError
from images import ImageError, process_image
from ratelimit import DiscoverRateLimitDep
from tts.deps import MediaStoreDep, WordAudioServiceDep

router = APIRouter(prefix="/photo-scans", tags=["photo-scans"])

PhotoScanAgentDep = Annotated[PhotoScanAgent, Depends(get_photo_scan_agent)]
DiscoveryAgentDep = Annotated[DiscoveryAgent, Depends(get_discovery_agent)]


@router.post("", response_model=PhotoScanOut, status_code=status.HTTP_201_CREATED)
async def create(
    current: CurrentAuthDep,
    session: SessionDep,
    agent: PhotoScanAgentDep,
    settings: SettingsDep,
    store: MediaStoreDep,
    _: DiscoverRateLimitDep,
    image: Annotated[UploadFile, File()],
) -> PhotoScanOut:
    raw = await image.read()
    if len(raw) > settings.image_max_bytes:
        raise ApiError("Image is too large.", code="image_too_large")
    try:
        image_bytes, media_type, width, height = process_image(
            raw,
            settings.image_max_dimension,
        )
    except ImageError as exc:
        raise ApiError("Invalid image.", code="invalid_image") from exc

    image_key = f"photo-scans/{uuid4()}.jpg"
    await store.put(image_key, image_bytes, media_type)
    try:
        return await create_photo_scan(
            session,
            current.account.id,
            image_bytes,
            media_type,
            image_key,
            width,
            height,
            agent,
            settings,
        )
    except Exception:
        await store.delete(image_key)
        raise


@router.post("/{scan_id}/add", response_model=PhotoScanAddOut)
async def add(
    scan_id: str,
    payload: PhotoScanAddRequest,
    current: CurrentAuthDep,
    session: SessionDep,
    agent: DiscoveryAgentDep,
    settings: SettingsDep,
    audio_service: WordAudioServiceDep,
    _: DiscoverRateLimitDep,
) -> PhotoScanAddOut:
    return await add_photo_objects(
        session,
        current.account.id,
        scan_id,
        payload.object_ids,
        agent,
        settings,
        audio_service,
    )


@router.delete("/{scan_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove(
    scan_id: str,
    current: CurrentAuthDep,
    session: SessionDep,
    store: MediaStoreDep,
) -> Response:
    await delete_photo_scan(session, current.account.id, scan_id, store)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
