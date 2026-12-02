from contextlib import asynccontextmanager
from io import BytesIO

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from PIL import Image
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool
from test_discovery import (
    FakeDiscoveryAgent,
    FakeEmailSender,
    FakeTTSProvider,
    bearer,
    request_and_verify,
)

from agents import AgentFailed
from config import Settings, get_settings
from database import get_session
from discovery.agent import get_discovery_agent
from discovery.photo_agent import get_photo_scan_agent
from discovery.photo_schemas import PhotoObject, PhotoScanOutput
from mailer import get_email_sender
from main import app
from models import Base
from tts.provider import get_tts_provider


def jpeg_bytes(width: int = 120, height: int = 90) -> bytes:
    image = Image.new("RGB", (width, height), (210, 180, 150))
    output = BytesIO()
    image.save(output, format="JPEG")
    return output.getvalue()


def scan_output() -> PhotoScanOutput:
    return PhotoScanOutput(
        objects=[
            PhotoObject(
                label_en="cup",
                label_zh="杯子",
                confidence=0.96,
                box=[0.1, 0.2, 0.4, 0.7],
                reason="A common everyday object.",
            ),
            PhotoObject(
                label_en="table",
                label_zh="桌子",
                confidence=0.9,
                box=[0.05, 0.6, 0.95, 0.98],
                reason="The surface under the cup.",
            ),
        ],
        warnings=[],
    )


class FakePhotoScanAgent:
    def __init__(self, output: PhotoScanOutput | None = None) -> None:
        self.output = output or scan_output()
        self.calls: list[tuple[bytes, str, str, int]] = []
        self.fail = False

    async def scan(
        self,
        image: bytes,
        media_type: str,
        native_language: str,
        max_objects: int,
    ) -> PhotoScanOutput:
        self.calls.append((image, media_type, native_language, max_objects))
        if self.fail:
            raise AgentFailed("provider failed")
        return self.output


@asynccontextmanager
async def photo_client(
    photo_agent: FakePhotoScanAgent,
    discovery_agent: FakeDiscoveryAgent,
    tts: FakeTTSProvider,
    media_root: str,
    *,
    select_limit: int = 3,
    max_bytes: int = 10 * 1024 * 1024,
):
    settings = Settings(
        auth_secret="test-secret",
        auth_code_resend_cooldown_seconds=0,
        auth_code_max_per_hour=1000,
        ai_model="deepseek:deepseek-flash",
        ai_prompt_version="discover-v1",
        tts_model="qwen-audio-3.1-tts-plus",
        tts_voice_us="longanfengyue_v3.1",
        tts_voice_uk="longanfengyue_v3.1",
        tts_format="mp3",
        tts_rate=1.0,
        media_root=media_root,
        media_url_prefix="/api/v1/audio",
        image_url_prefix="/api/v1/images",
        image_max_bytes=max_bytes,
        image_max_dimension=2048,
        photo_scan_max_objects=6,
        photo_scan_max_select=select_limit,
        rate_limit_discover_per_minute=1000,
    )
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        poolclass=StaticPool,
        connect_args={"check_same_thread": False},
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False)

    async def override_session():
        async with session_factory() as session:
            yield session

    sender = FakeEmailSender()
    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_email_sender] = lambda: sender
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_photo_scan_agent] = lambda: photo_agent
    app.dependency_overrides[get_discovery_agent] = lambda: discovery_agent
    app.dependency_overrides[get_tts_provider] = lambda: tts

    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client, sender, session_factory
    finally:
        app.dependency_overrides.clear()
        await engine.dispose()


@pytest_asyncio.fixture
async def photo_env(tmp_path):
    photo_agent = FakePhotoScanAgent()
    discovery_agent = FakeDiscoveryAgent()
    tts = FakeTTSProvider()
    async with photo_client(photo_agent, discovery_agent, tts, str(tmp_path)) as (
        http,
        sender,
        sessions,
    ):
        yield http, sender, sessions, photo_agent, discovery_agent


async def create_scan(client, headers) -> dict:
    response = await client.post(
        "/api/v1/photo-scans",
        headers=headers,
        files={"image": ("photo.jpg", jpeg_bytes(), "image/jpeg")},
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.mark.asyncio
async def test_photo_scan_returns_objects_and_boxes(photo_env) -> None:
    http, sender, _, photo_agent, _ = photo_env
    verified = await request_and_verify(http, sender, "scan@example.com")
    headers = bearer(verified["session_token"])

    body = await create_scan(http, headers)

    assert body["id"]
    assert body["width"] == 120
    assert body["height"] == 90
    assert body["image_url"].startswith("/api/v1/images/photo-scans/")
    assert [item["label_en"] for item in body["objects"]] == ["cup", "table"]
    assert body["objects"][0]["box"] == [0.1, 0.2, 0.4, 0.7]
    assert photo_agent.calls[0][2] == "zh"
    assert photo_agent.calls[0][3] == 6


@pytest.mark.asyncio
async def test_photo_scan_rejects_invalid_image(photo_env) -> None:
    http, sender, _, _, _ = photo_env
    verified = await request_and_verify(http, sender, "invalid@example.com")
    headers = bearer(verified["session_token"])

    response = await http.post(
        "/api/v1/photo-scans",
        headers=headers,
        files={"image": ("photo.jpg", b"not-an-image", "image/jpeg")},
    )

    assert response.status_code == 400
    assert response.json()["code"] == "invalid_image"


@pytest.mark.asyncio
async def test_photo_scan_rejects_large_image(tmp_path) -> None:
    photo_agent = FakePhotoScanAgent()
    discovery_agent = FakeDiscoveryAgent()
    tts = FakeTTSProvider()
    async with photo_client(
        photo_agent,
        discovery_agent,
        tts,
        str(tmp_path),
        max_bytes=10,
    ) as (http, sender, _):
        verified = await request_and_verify(http, sender, "large@example.com")
        headers = bearer(verified["session_token"])
        response = await http.post(
            "/api/v1/photo-scans",
            headers=headers,
            files={"image": ("photo.jpg", jpeg_bytes(), "image/jpeg")},
        )
        assert response.status_code == 400
        assert response.json()["code"] == "image_too_large"


@pytest.mark.asyncio
async def test_photo_scan_agent_failure(photo_env) -> None:
    http, sender, _, photo_agent, _ = photo_env
    verified = await request_and_verify(http, sender, "fail@example.com")
    headers = bearer(verified["session_token"])
    photo_agent.fail = True

    response = await http.post(
        "/api/v1/photo-scans",
        headers=headers,
        files={"image": ("photo.jpg", jpeg_bytes(), "image/jpeg")},
    )

    assert response.status_code == 502
    assert response.json()["code"] == "photo_scan_failed"


@pytest.mark.asyncio
async def test_add_objects_creates_word_cards_and_timeline_images(photo_env) -> None:
    http, sender, _, _, _ = photo_env
    verified = await request_and_verify(http, sender, "add@example.com")
    headers = bearer(verified["session_token"])
    scan = await create_scan(http, headers)
    object_ids = [item["id"] for item in scan["objects"]]

    response = await http.post(
        f"/api/v1/photo-scans/{scan['id']}/add",
        headers=headers,
        json={"object_ids": object_ids},
    )

    assert response.status_code == 200, response.text
    body = response.json()
    assert len(body["items"]) == 2
    assert {item["word"]["spelling"] for item in body["items"]} == {"cup", "table"}
    assert all(item["image_url"] == scan["image_url"] for item in body["items"])
    assert all(item["status"] == "ready" for item in body["items"])

    timeline = await http.get("/api/v1/timeline", headers=headers)
    assert timeline.status_code == 200, timeline.text
    items = timeline.json()["items"]
    word_items = [item for item in items if item["type"] == "word"]
    assert len(word_items) == 2
    assert all(item["image_url"] == scan["image_url"] for item in word_items)


@pytest.mark.asyncio
async def test_add_objects_is_idempotent(photo_env) -> None:
    http, sender, _, _, discovery_agent = photo_env
    verified = await request_and_verify(http, sender, "idempotent@example.com")
    headers = bearer(verified["session_token"])
    scan = await create_scan(http, headers)
    object_ids = [scan["objects"][0]["id"]]

    first = await http.post(
        f"/api/v1/photo-scans/{scan['id']}/add",
        headers=headers,
        json={"object_ids": object_ids},
    )
    second = await http.post(
        f"/api/v1/photo-scans/{scan['id']}/add",
        headers=headers,
        json={"object_ids": object_ids},
    )

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["items"][0]["id"] == second.json()["items"][0]["id"]
    assert len(discovery_agent.calls) == 1


@pytest.mark.asyncio
async def test_add_objects_respects_selection_limit(tmp_path) -> None:
    photo_agent = FakePhotoScanAgent()
    discovery_agent = FakeDiscoveryAgent()
    tts = FakeTTSProvider()
    async with photo_client(
        photo_agent,
        discovery_agent,
        tts,
        str(tmp_path),
        select_limit=1,
    ) as (http, sender, _):
        verified = await request_and_verify(http, sender, "limit@example.com")
        headers = bearer(verified["session_token"])
        scan = await create_scan(http, headers)
        object_ids = [item["id"] for item in scan["objects"]]

        response = await http.post(
            f"/api/v1/photo-scans/{scan['id']}/add",
            headers=headers,
            json={"object_ids": object_ids},
        )

        assert response.status_code == 400
        assert response.json()["code"] == "too_many_objects"


@pytest.mark.asyncio
async def test_photo_scan_account_isolation(photo_env) -> None:
    http, sender, _, _, _ = photo_env
    owner = await request_and_verify(http, sender, "owner@example.com")
    other = await request_and_verify(http, sender, "other@example.com")
    scan = await create_scan(http, bearer(owner["session_token"]))
    other_headers = bearer(other["session_token"])

    add = await http.post(
        f"/api/v1/photo-scans/{scan['id']}/add",
        headers=other_headers,
        json={"object_ids": [scan["objects"][0]["id"]]},
    )
    image = await http.get(scan["image_url"], headers=other_headers)
    delete = await http.delete(f"/api/v1/photo-scans/{scan['id']}", headers=other_headers)

    assert add.status_code == 404
    assert image.status_code == 404
    assert delete.status_code == 404


@pytest.mark.asyncio
async def test_delete_unused_scan_removes_image(photo_env) -> None:
    http, sender, _, _, _ = photo_env
    verified = await request_and_verify(http, sender, "unused@example.com")
    headers = bearer(verified["session_token"])
    scan = await create_scan(http, headers)

    response = await http.delete(f"/api/v1/photo-scans/{scan['id']}", headers=headers)

    assert response.status_code == 204
    image = await http.get(scan["image_url"], headers=headers)
    assert image.status_code == 404
    add = await http.post(
        f"/api/v1/photo-scans/{scan['id']}/add",
        headers=headers,
        json={"object_ids": [scan["objects"][0]["id"]]},
    )
    assert add.status_code == 404


@pytest.mark.asyncio
async def test_delete_used_scan_is_rejected(photo_env) -> None:
    http, sender, _, _, _ = photo_env
    verified = await request_and_verify(http, sender, "used@example.com")
    headers = bearer(verified["session_token"])
    scan = await create_scan(http, headers)
    await http.post(
        f"/api/v1/photo-scans/{scan['id']}/add",
        headers=headers,
        json={"object_ids": [scan["objects"][0]["id"]]},
    )

    response = await http.delete(f"/api/v1/photo-scans/{scan['id']}", headers=headers)

    assert response.status_code == 409
    assert response.json()["code"] == "photo_scan_in_use"


@pytest.mark.asyncio
async def test_deleting_one_card_keeps_shared_image(photo_env) -> None:
    http, sender, _, _, _ = photo_env
    verified = await request_and_verify(http, sender, "shared@example.com")
    headers = bearer(verified["session_token"])
    scan = await create_scan(http, headers)
    object_ids = [item["id"] for item in scan["objects"]]
    added = await http.post(
        f"/api/v1/photo-scans/{scan['id']}/add",
        headers=headers,
        json={"object_ids": object_ids},
    )
    items = added.json()["items"]

    response = await http.delete(
        f"/api/v1/discoveries/{items[0]['id']}",
        headers=headers,
    )

    assert response.status_code == 204
    image = await http.get(scan["image_url"], headers=headers)
    assert image.status_code == 200
    timeline = await http.get("/api/v1/timeline", headers=headers)
    word_items = [item for item in timeline.json()["items"] if item["type"] == "word"]
    assert len(word_items) == 1
    assert word_items[0]["image_url"] == scan["image_url"]


@pytest.mark.asyncio
async def test_deleting_last_card_removes_scan_image(photo_env) -> None:
    http, sender, _, _, _ = photo_env
    verified = await request_and_verify(http, sender, "last-card@example.com")
    headers = bearer(verified["session_token"])
    scan = await create_scan(http, headers)
    added = await http.post(
        f"/api/v1/photo-scans/{scan['id']}/add",
        headers=headers,
        json={"object_ids": [scan["objects"][0]["id"]]},
    )
    discovery_id = added.json()["items"][0]["id"]

    response = await http.delete(
        f"/api/v1/discoveries/{discovery_id}",
        headers=headers,
    )

    assert response.status_code == 204
    image = await http.get(scan["image_url"], headers=headers)
    assert image.status_code == 404
    add = await http.post(
        f"/api/v1/photo-scans/{scan['id']}/add",
        headers=headers,
        json={"object_ids": [scan["objects"][1]["id"]]},
    )
    assert add.status_code == 404
