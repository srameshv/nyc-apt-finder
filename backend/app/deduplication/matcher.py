import logging
from datetime import datetime, timezone
from uuid import UUID

import usaddress
from rapidfuzz import fuzz
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.listing import Listing, ListingSource
from app.scrapers.base import RawListing

logger = logging.getLogger(__name__)

_STREET_ABBR = {
    "ST": "STREET", "AVE": "AVENUE", "BLVD": "BOULEVARD",
    "DR": "DRIVE", "PL": "PLACE", "CT": "COURT",
    "LN": "LANE", "RD": "ROAD", "HWY": "HIGHWAY",
    "PKWY": "PARKWAY", "W": "WEST", "E": "EAST",
    "N": "NORTH", "S": "SOUTH",
}

_UNIT_TAGS = {
    "OccupancyIdentifier", "OccupancyType",
    "SubaddressIdentifier", "SubaddressType",
}


def normalize_address(raw: str) -> str:
    try:
        tagged, _ = usaddress.tag(raw)
    except usaddress.RepeatedLabelError:
        return raw.upper().strip()

    parts = []
    for label, value in tagged.items():
        if label in _UNIT_TAGS:
            continue
        token = value.upper()
        token = _STREET_ABBR.get(token, token)
        parts.append(token)

    return " ".join(parts) if parts else raw.upper().strip()


def _is_same_listing(norm_addr: str, price: int, beds: float,
                      existing: Listing) -> bool:
    existing_norm = normalize_address(existing.canonical_address)
    if fuzz.ratio(norm_addr, existing_norm) < 92:
        return False
    if existing.price and abs(existing.price - price) > 5000:
        return False
    if existing.beds is not None and abs(float(existing.beds) - beds) > 0.5:
        return False
    return True


async def deduplicate(raw_listings: list[RawListing], session: AsyncSession) -> int:
    inserted = 0

    all_listings_result = await session.execute(
        select(Listing).where(Listing.is_active == True)
    )
    existing_listings: list[Listing] = list(all_listings_result.scalars().all())
    existing_source_urls_result = await session.execute(
        select(ListingSource.source_url)
    )
    existing_urls: set[str] = set(existing_source_urls_result.scalars().all())

    now = datetime.now(timezone.utc)

    for raw in raw_listings:
        # Skip if this exact URL has already been scraped
        if raw.source_url in existing_urls:
            # Still update last_seen on the parent listing
            src_result = await session.execute(
                select(ListingSource).where(ListingSource.source_url == raw.source_url)
            )
            src = src_result.scalar_one_or_none()
            if src:
                listing_result = await session.execute(
                    select(Listing).where(Listing.id == src.listing_id)
                )
                listing = listing_result.scalar_one_or_none()
                if listing:
                    listing.last_seen_at = now
            continue

        norm_addr = normalize_address(raw.address)

        # Try to find an existing listing to merge into
        matched_listing: Listing | None = None
        for candidate in existing_listings:
            if _is_same_listing(norm_addr, raw.price, raw.beds, candidate):
                matched_listing = candidate
                break

        if matched_listing is None:
            matched_listing = Listing(
                canonical_address=norm_addr,
                unit=raw.unit,
                latitude=raw.latitude,
                longitude=raw.longitude,
                neighborhood=raw.neighborhood,
                price=raw.price,
                beds=raw.beds,
                baths=raw.baths,
                sqft=raw.sqft,
                amenities=raw.amenities,
                description=raw.description,
                available_date=raw.available_date,
                images=raw.images,
            )
            session.add(matched_listing)
            await session.flush()
            existing_listings.append(matched_listing)
            inserted += 1
        else:
            # Update mutable fields from fresh scrape
            matched_listing.last_seen_at = now
            if raw.price:
                matched_listing.price = raw.price
            if raw.description and not matched_listing.description:
                matched_listing.description = raw.description
            if raw.images and not matched_listing.images:
                matched_listing.images = raw.images

        source = ListingSource(
            listing_id=matched_listing.id,
            platform=raw.platform,
            source_id=raw.source_id,
            source_url=raw.source_url,
            raw_data=raw.raw_json if len(str(raw.raw_json)) < 50_000 else {},
        )
        session.add(source)
        existing_urls.add(raw.source_url)

    await session.commit()
    logger.info("Deduplication: %d new listings inserted", inserted)
    return inserted
