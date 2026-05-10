import logging
from datetime import datetime, timedelta, timezone

import resend
from jinja2 import Environment, PackageLoader, select_autoescape
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.config import settings
from app.models.listing import Listing, ListingScore, UserPreferences

logger = logging.getLogger(__name__)

_env = Environment(
    loader=PackageLoader("app", "templates"),
    autoescape=select_autoescape(["html", "xml"]),  # XSS: auto-escape all HTML output
)

DEFAULT_USER_ID = "default"


async def send_daily_digest(session: AsyncSession) -> None:
    prefs_result = await session.execute(
        select(UserPreferences).where(UserPreferences.user_id == DEFAULT_USER_ID)
    )
    prefs = prefs_result.scalar_one_or_none()
    if not prefs or not prefs.digest_enabled or not prefs.email:
        logger.info("Digest skipped: no prefs, digest disabled, or no email set")
        return

    yesterday = datetime.now(timezone.utc) - timedelta(days=1)
    result = await session.execute(
        select(Listing)
        .where(Listing.is_active == True, Listing.first_seen_at >= yesterday)
        .options(selectinload(Listing.scores))
    )
    new_listings = list(result.scalars().all())

    def score_for(l: Listing) -> float:
        for s in (l.scores or []):
            if s.user_id == DEFAULT_USER_ID:
                return float(s.total_score or 0)
        return 0.0

    top_listings = sorted(new_listings, key=score_for, reverse=True)[:10]

    if not top_listings:
        logger.info("No new listings today — skipping digest")
        return

    listings_data = [
        {
            "address": listing.canonical_address,
            "neighborhood": listing.neighborhood or "",
            "price": f"${(listing.price or 0) // 100:,}",
            "beds": float(listing.beds or 0),
            "baths": float(listing.baths or 0),
            "score": round(score_for(listing), 1),
            "rent_stabilized": listing.rent_stabilized,
        }
        for listing in top_listings
    ]

    template = _env.get_template("digest.html")
    html = template.render(
        listings=listings_data,
        count=len(top_listings),
        date=datetime.now(timezone.utc).strftime("%B %d, %Y"),
    )

    resend.api_key = settings.resend_api_key
    resend.Emails.send({
        "from": settings.email_from,
        "to": [prefs.email],
        "subject": f"NYC Apartments: {len(top_listings)} new top listings — {datetime.now(timezone.utc).strftime('%b %d')}",
        "html": html,
    })
    logger.info("Digest sent to %s (%d listings)", prefs.email, len(top_listings))
