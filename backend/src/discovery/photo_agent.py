from functools import lru_cache
from typing import Protocol

from pydantic_ai import BinaryContent

from agents import AgentRuntime, AgentSpec, get_vision_agent_runtime, register
from discovery.photo_schemas import PhotoScanOutput


class PhotoScanAgent(Protocol):
    async def scan(
        self,
        image: bytes,
        media_type: str,
        native_language: str,
        max_objects: int,
    ) -> PhotoScanOutput: ...


SYSTEM_PROMPT = """
You name everyday objects in a photo for an English learner.

Return up to the requested number of separate, nameable objects. Rank them by how
useful the English word is to an everyday learner. Skip people, faces, body parts
(hands, arms, fingers), crowds, text, logos, and vague background.

For every object:
- label_en: one natural English noun or short noun phrase.
- label_zh: the same object in the learner's native language.
- confidence: 0 to 1. Use a lower value when the object is unclear.
- box: [x1, y1, x2, y2] normalized to 0..1 from the top-left corner of the
  image. The box must tightly surround the object.
- reason: one short phrase explaining why this object is useful.

Rules:
- Return separate objects, not a scene description.
- Do not return the same label twice.
- Do not infer age, gender, identity, or any personal information.
- Do not name people, faces, or body parts, even when they hold an object.
- If you cannot find a clear object, return an empty list.
- Return only the structured result. Do not add Markdown or prose.
""".strip()


SPEC = register(
    AgentSpec(
        name="photo_scan",
        prompt_version="photo-scan-v2",
        system_prompt=SYSTEM_PROMPT,
        output_type=PhotoScanOutput,
        error_code="photo_scan_failed",
        error_message="The photo scan agent failed.",
        timeout_seconds=30.0,
        max_attempts=2,
    )
)


class PydanticAIPhotoScanAgent:
    def __init__(self, runtime: AgentRuntime) -> None:
        self._runtime = runtime

    async def scan(
        self,
        image: bytes,
        media_type: str,
        native_language: str,
        max_objects: int,
    ) -> PhotoScanOutput:
        prompt = (
            f"Learner native language: {native_language}\n"
            f"Max objects: {max_objects}\n"
            "Name the objects in this photo."
        )
        content: list = [
            BinaryContent(data=image, media_type=media_type or "image/jpeg"),
            prompt,
        ]
        return await self._runtime.run(SPEC, content)


@lru_cache
def get_photo_scan_agent() -> PhotoScanAgent:
    return PydanticAIPhotoScanAgent(get_vision_agent_runtime())
