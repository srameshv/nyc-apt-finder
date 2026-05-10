from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.auth import require_auth
from app.database import get_session
from app.models.listing import BuildingEnrichment, Listing, ListingScore, PipelineEntry
from app.schemas.listing import BuildingEnrichmentOut, ListingListOut, ListingOut

router = APIRouter(tags=["listings"], dependencies=[Depends(require_auth)])

DEFAULT_USER_ID = "default"


@router.get("/listings", response_model=list[ListingListOut])
async def get_listings(
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    min_beds: float | None = None,
    max_price: int | None = None,
    neighborhood: str | None = None,
    sort: str = Query(default="score", pattern="^(score|price|date)$"),
    session: AsyncSession = Depends(get_session),
) -> list[ListingListOut]:
    stmt = (
        select(Listing)
        .where(Listing.is_active == True)
        .options(
            selectinload(Listing.scores)
        )
    )
    if min_beds is not None:
        stmt = stmt.where(Listing.beds >= min_beds)
    if max_price is not None:
        stmt = stmt.where(Listing.price <= max_price * 100)
    if neighborhood:
        stmt = stmt.where(Listing.neighborhood.ilike(f"%{neighborhood}%"))

    result = await session.execute(stmt)
    listings = list(result.scalars().all())

    def get_score(l: Listing) -> float:
        for s in (l.scores or []):
            if s.user_id == DEFAULT_USER_ID:
                return float(s.total_score or 0)
        return 0.0

    if sort == "score":
        listings.sort(key=get_score, reverse=True)
    elif sort == "price":
        listings.sort(key=lambda l: l.price or 0)
    elif sort == "date":
        listings.sort(key=lambda l: l.first_seen_at, reverse=True)

    start = (page - 1) * limit
    page_listings = listings[start : start + limit]

    out = []
    for listing in page_listings:
        score_obj = next((s for s in (listing.scores or []) if s.user_id == DEFAULT_USER_ID), None)
        item = ListingListOut(
            id=listing.id,
            canonical_address=listing.canonical_address,
            unit=listing.unit,
            neighborhood=listing.neighborhood,
            borough=listing.borough,
            price=listing.price,
            beds=listing.beds,
            baths=listing.baths,
            sqft=listing.sqft,
            amenities=listing.amenities or [],
            available_date=listing.available_date,
            images=listing.images or [],
            rent_stabilized=listing.rent_stabilized,
            first_seen_at=listing.first_seen_at,
            score=score_obj,
        )
        out.append(item)
    return out


@router.get("/listings/{listing_id}", response_model=ListingOut)
async def get_listing(
    listing_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> ListingOut:
    result = await session.execute(
        select(Listing)
        .where(Listing.id == listing_id)
        .options(selectinload(Listing.sources), selectinload(Listing.scores))
    )
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    score_obj = next((s for s in (listing.scores or []) if s.user_id == DEFAULT_USER_ID), None)
    return ListingOut(
        **{c.name: getattr(listing, c.name) for c in Listing.__table__.columns},
        sources=listing.sources or [],
        score=score_obj,
    )


@router.post("/listings/{listing_id}/save", status_code=201)
async def save_listing(
    listing_id: UUID,
    session: AsyncSession = Depends(get_session),
) -> dict:
    result = await session.execute(select(Listing).where(Listing.id == listing_id))
    listing = result.scalar_one_or_none()
    if not listing:
        raise HTTPException(status_code=404, detail="Listing not found")

    existing = await session.execute(
        select(PipelineEntry).where(
            PipelineEntry.listing_id == listing_id,
            PipelineEntry.user_id == DEFAULT_USER_ID,
        )
    )
    if existing.scalar_one_or_none():
        return {"status": "already_saved"}

    entry = PipelineEntry(listing_id=listing_id, user_id=DEFAULT_USER_ID, stage="saved")
    session.add(entry)
    await session.commit()
    return {"status": "saved"}
