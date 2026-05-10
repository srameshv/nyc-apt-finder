from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_auth
from app.database import get_session
from app.models.listing import UserPreferences
from app.schemas.preferences import PreferencesOut, PreferencesUpdate

router = APIRouter(prefix="/preferences", tags=["preferences"], dependencies=[Depends(require_auth)])

DEFAULT_USER_ID = "default"


async def _get_or_create_prefs(session: AsyncSession) -> UserPreferences:
    result = await session.execute(
        select(UserPreferences).where(UserPreferences.user_id == DEFAULT_USER_ID)
    )
    prefs = result.scalar_one_or_none()
    if prefs is None:
        prefs = UserPreferences(user_id=DEFAULT_USER_ID)
        session.add(prefs)
        await session.commit()
        await session.refresh(prefs)
    return prefs


@router.get("", response_model=PreferencesOut)
async def get_preferences(session: AsyncSession = Depends(get_session)) -> PreferencesOut:
    return await _get_or_create_prefs(session)


@router.put("", response_model=PreferencesOut)
async def update_preferences(
    body: PreferencesUpdate,
    session: AsyncSession = Depends(get_session),
) -> PreferencesOut:
    prefs = await _get_or_create_prefs(session)

    for field, value in body.model_dump(exclude_unset=True).items():
        setattr(prefs, field, value)

    await session.commit()
    await session.refresh(prefs)

    # Trigger async score recomputation (fire-and-forget)
    import asyncio
    from app.scoring.engine import score_all_listings
    from app.database import AsyncSessionLocal

    async def _recompute():
        async with AsyncSessionLocal() as s:
            await score_all_listings(s)

    asyncio.create_task(_recompute())

    return prefs
