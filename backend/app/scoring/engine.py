import logging
from datetime import date, datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.listing import BuildingEnrichment, Listing, ListingScore, UserPreferences

logger = logging.getLogger(__name__)

DEFAULT_USER_ID = "default"


def _price_score(listing_price: int | None, max_price: int | None) -> float:
    if not listing_price or not max_price:
        return 50.0
    ratio = listing_price / max_price
    return max(0.0, min(100.0, (1.2 - ratio) / 0.4 * 100))


def _neighborhood_score(neighborhood: str | None, preferred: list) -> float:
    if not preferred:
        return 50.0
    return 100.0 if neighborhood and neighborhood.lower() in [n.lower() for n in preferred] else 0.0


def _amenities_score(listing_amenities: list, required: list) -> float:
    if not required:
        return 100.0
    listing_set = {a.lower() for a in listing_amenities}
    required_set = {a.lower() for a in required}
    return (len(required_set & listing_set) / len(required_set)) * 100


def _building_quality_score(
    enrichment: BuildingEnrichment | None, rent_stabilized: bool | None
) -> float:
    if enrichment is None:
        base = 70.0
    else:
        open_v = enrichment.hpd_open_violations or 0
        bedbug = enrichment.bedbug_reports_count or 0
        complaints = enrichment.complaints_311_count or 0
        base = max(0.0, 100.0 - open_v * 5 - bedbug * 20 - complaints * 0.5)

    stabilized_bonus = 15.0 if rent_stabilized else 0.0
    return min(100.0, base + stabilized_bonus)


def _move_in_score(
    available_date: date | None, target: date | None, flexibility_days: int
) -> float:
    if not available_date or not target:
        return 50.0
    delta = abs((available_date - target).days)
    flex = max(flexibility_days, 1)
    return max(0.0, 100.0 - delta / flex * 100)


def compute_score(
    listing: Listing,
    enrichment: BuildingEnrichment | None,
    prefs: UserPreferences,
) -> ListingScore:
    ps = _price_score(listing.price, prefs.max_price)
    ns = _neighborhood_score(listing.neighborhood, prefs.neighborhoods or [])
    ams = _amenities_score(listing.amenities or [], prefs.required_amenities or [])
    bqs = _building_quality_score(enrichment, listing.rent_stabilized)
    mis = _move_in_score(listing.available_date, prefs.move_in_date, prefs.move_in_flexibility_days or 14)

    wp = prefs.weight_price or 30
    wn = prefs.weight_neighborhood or 25
    wa = prefs.weight_amenities or 20
    wb = prefs.weight_building_quality or 15
    wm = prefs.weight_move_in_date or 10
    total_weight = wp + wn + wa + wb + wm

    total = (ps * wp + ns * wn + ams * wa + bqs * wb + mis * wm) / max(total_weight, 1)

    return ListingScore(
        listing_id=listing.id,
        user_id=prefs.user_id,
        total_score=round(total, 2),
        price_score=round(ps, 2),
        neighborhood_score=round(ns, 2),
        amenities_score=round(ams, 2),
        building_quality_score=round(bqs, 2),
        move_in_date_score=round(mis, 2),
        computed_at=datetime.now(timezone.utc),
    )


async def score_all_listings(session: AsyncSession) -> None:
    prefs_result = await session.execute(
        select(UserPreferences).where(UserPreferences.user_id == DEFAULT_USER_ID)
    )
    prefs = prefs_result.scalar_one_or_none()
    if not prefs:
        logger.warning("No preferences found for user %s — skipping scoring", DEFAULT_USER_ID)
        return

    listings_result = await session.execute(select(Listing).where(Listing.is_active == True))
    listings = list(listings_result.scalars().all())
    logger.info("Scoring %d listings", len(listings))

    enrichments_result = await session.execute(select(BuildingEnrichment))
    enrichments = {e.canonical_address: e for e in enrichments_result.scalars().all()}

    existing_scores_result = await session.execute(
        select(ListingScore).where(ListingScore.user_id == DEFAULT_USER_ID)
    )
    existing_scores = {s.listing_id: s for s in existing_scores_result.scalars().all()}

    for listing in listings:
        enrichment = enrichments.get(listing.canonical_address)
        score = compute_score(listing, enrichment, prefs)

        if listing.id in existing_scores:
            existing = existing_scores[listing.id]
            existing.total_score = score.total_score
            existing.price_score = score.price_score
            existing.neighborhood_score = score.neighborhood_score
            existing.amenities_score = score.amenities_score
            existing.building_quality_score = score.building_quality_score
            existing.move_in_date_score = score.move_in_date_score
            existing.computed_at = score.computed_at
        else:
            session.add(score)

    await session.commit()
    logger.info("Scoring complete")
