from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from clock import utcnow
from errors import ApiError
from memory.layer import AboutMemoryWrite, get_memory_layer
from memory.service import bump_context_version
from models import MemoryItem, SoulProfile
from soul.schemas import InitialSoul, SoulItemCreate, SoulItemUpdate, SoulUpdate


async def get_profile(session: AsyncSession, account_id: str) -> SoulProfile:
    profile = await session.get(SoulProfile, account_id)
    if profile is None:
        raise ApiError("Soul not found.", status_code=404, code="soul_not_found")
    return profile


async def get_soul(
    session: AsyncSession,
    account_id: str,
) -> tuple[SoulProfile, list[MemoryItem]]:
    profile = await get_profile(session, account_id)
    items = await session.scalars(
        select(MemoryItem)
        .where(
            MemoryItem.account_id == account_id,
            MemoryItem.scope == "about",
            MemoryItem.status == "active",
            MemoryItem.deleted_at.is_(None),
        )
        .order_by(MemoryItem.created_at)
    )
    return profile, list(items)


async def bind_initial_soul(
    session: AsyncSession,
    account_id: str,
    initial_soul: InitialSoul,
) -> SoulProfile:
    existing = await session.get(SoulProfile, account_id)
    if existing is not None:
        return existing

    profile = SoulProfile(
        account_id=account_id,
        native_language=initial_soul.native_language,
        age=initial_soul.age,
        gender=initial_soul.gender,
    )
    session.add(profile)
    for raw_interest in initial_soul.interests:
        interest = raw_interest.strip()
        if interest:
            await get_memory_layer().write_memory(
                session,
                account_id,
                AboutMemoryWrite(kind="interest", text=interest),
                source_type="onboarding",
                source_id="onboarding",
            )
    await session.flush()
    return profile


async def update_soul(
    session: AsyncSession,
    account_id: str,
    payload: SoulUpdate,
) -> tuple[SoulProfile, list[MemoryItem]]:
    profile = await get_profile(session, account_id)
    fields = payload.model_fields_set

    if "native_language" in fields:
        if payload.native_language is None:
            raise ApiError(
                "native_language is required.",
                code="native_language_required",
            )
        profile.native_language = payload.native_language
    if "age" in fields:
        profile.age = payload.age
    if "gender" in fields:
        profile.gender = payload.gender
    if "auto_extract" in fields and payload.auto_extract is not None:
        profile.auto_extract = payload.auto_extract

    profile.updated_at = utcnow()
    await bump_context_version(session, account_id)
    await session.commit()
    return await get_soul(session, account_id)


async def create_item(
    session: AsyncSession,
    account_id: str,
    payload: SoulItemCreate,
) -> MemoryItem:
    await get_profile(session, account_id)
    result = await get_memory_layer().write_memory(
        session,
        account_id,
        AboutMemoryWrite(kind=payload.kind, text=payload.text),
        source_type="user_edit",
        source_id="user_edit",
    )
    await session.commit()
    item = await session.get(MemoryItem, result.memory_id)
    if item is None:
        raise ApiError("Soul item not found.", status_code=404, code="soul_item_not_found")
    await session.refresh(item)
    return item


async def update_item(
    session: AsyncSession,
    account_id: str,
    item_id: str,
    payload: SoulItemUpdate,
) -> MemoryItem:
    fields = payload.model_fields_set
    kind = payload.kind if "kind" in fields else None
    text = payload.text if "text" in fields else None
    if "kind" in fields and kind is None:
        raise ApiError("kind is required.", code="kind_required")
    if "text" in fields and text is None:
        raise ApiError("text is required.", code="text_required")
    await get_memory_layer().write_memory(
        session,
        account_id,
        AboutMemoryWrite(action="update", item_id=item_id, kind=kind, text=text),
        source_type="user_edit",
        source_id="user_edit",
    )
    await session.commit()
    item = await session.get(MemoryItem, item_id)
    if item is None:
        raise ApiError("Soul item not found.", status_code=404, code="soul_item_not_found")
    await session.refresh(item)
    return item


async def delete_item(session: AsyncSession, account_id: str, item_id: str) -> None:
    await get_memory_layer().write_memory(
        session,
        account_id,
        AboutMemoryWrite(action="delete", item_id=item_id),
        source_type="user_edit",
        source_id="user_edit",
    )
    await session.commit()
