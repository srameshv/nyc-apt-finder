from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import require_auth
from app.database import get_session
from app.models.listing import PipelineEntry
from app.schemas.pipeline import PipelineEntryOut, PipelineEntryUpdate

router = APIRouter(prefix="/pipeline", tags=["pipeline"], dependencies=[Depends(require_auth)])

DEFAULT_USER_ID = "default"

_STAGE_ORDER = ["saved", "contacted", "toured", "decided"]


@router.get("", response_model=list[PipelineEntryOut])
async def get_pipeline(
    stage: str | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
) -> list[PipelineEntryOut]:
    stmt = select(PipelineEntry).where(PipelineEntry.user_id == DEFAULT_USER_ID)
    if stage:
        stmt = stmt.where(PipelineEntry.stage == stage)
    result = await session.execute(stmt)
    return list(result.scalars().all())


@router.post("/{entry_id}/advance", response_model=PipelineEntryOut)
async def advance_stage(
    entry_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> PipelineEntryOut:
    result = await session.execute(
        select(PipelineEntry).where(
            PipelineEntry.id == entry_id,
            PipelineEntry.user_id == DEFAULT_USER_ID,
        )
    )
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Pipeline entry not found")

    current_idx = _STAGE_ORDER.index(entry.stage) if entry.stage in _STAGE_ORDER else -1
    if current_idx >= len(_STAGE_ORDER) - 1:
        raise HTTPException(status_code=400, detail="Already at final stage")

    entry.stage = _STAGE_ORDER[current_idx + 1]
    now = datetime.now(timezone.utc)
    if entry.stage == "contacted":
        entry.contacted_at = now
    elif entry.stage == "toured":
        entry.tour_scheduled_at = now
    elif entry.stage == "decided":
        entry.decided_at = now

    await session.commit()
    await session.refresh(entry)
    return entry


@router.patch("/{entry_id}", response_model=PipelineEntryOut)
async def update_entry(
    entry_id: UUID,
    body: PipelineEntryUpdate,
    session: AsyncSession = Depends(get_session),
) -> PipelineEntryOut:
    result = await session.execute(
        select(PipelineEntry).where(
            PipelineEntry.id == entry_id,
            PipelineEntry.user_id == DEFAULT_USER_ID,
        )
    )
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Pipeline entry not found")

    if body.stage is not None:
        if body.stage not in _STAGE_ORDER:
            raise HTTPException(status_code=400, detail=f"Invalid stage: {body.stage}")
        entry.stage = body.stage
    if body.decision is not None:
        if body.decision not in ("apply", "pass", None):
            raise HTTPException(status_code=400, detail="Decision must be 'apply' or 'pass'")
        entry.decision = body.decision
    if body.notes is not None:
        entry.notes = body.notes
    if body.contacted_at is not None:
        entry.contacted_at = body.contacted_at
    if body.tour_scheduled_at is not None:
        entry.tour_scheduled_at = body.tour_scheduled_at
    if body.decided_at is not None:
        entry.decided_at = body.decided_at

    await session.commit()
    await session.refresh(entry)
    return entry


@router.delete("/{entry_id}", status_code=204)
async def remove_from_pipeline(
    entry_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> None:
    result = await session.execute(
        select(PipelineEntry).where(
            PipelineEntry.id == entry_id,
            PipelineEntry.user_id == DEFAULT_USER_ID,
        )
    )
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Pipeline entry not found")
    await session.delete(entry)
    await session.commit()
