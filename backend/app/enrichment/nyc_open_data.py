import logging
from datetime import date, datetime, timedelta, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.models.listing import BuildingEnrichment, Listing

logger = logging.getLogger(__name__)

_BASE = "https://data.cityofnewyork.us/resource"
_CACHE_TTL_DAYS = 7


def _socrata_headers() -> dict:
    headers = {"Accept": "application/json"}
    if settings.nyc_app_token:
        headers["X-App-Token"] = settings.nyc_app_token
    return headers


async def _socrata_get(client: httpx.AsyncClient, endpoint: str, params: dict) -> list[dict]:
    try:
        resp = await client.get(
            f"{_BASE}/{endpoint}",
            params=params,
            headers=_socrata_headers(),
            timeout=15,
        )
        resp.raise_for_status()
        return resp.json()
    except Exception:
        logger.exception("Socrata request failed: %s %s", endpoint, params)
        return []


def _parse_date(s: str | None) -> date | None:
    if not s:
        return None
    try:
        return date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


async def _fetch_hpd_violations(client: httpx.AsyncClient, address: str) -> dict:
    rows = await _socrata_get(client, "wvxf-dwi5.json", {
        "$where": f"address='{address}'",
        "$limit": 500,
        "$order": "inspectiondate DESC",
    })
    open_count = sum(1 for r in rows if r.get("violationstatus", "").upper() == "OPEN")
    dates = [_parse_date(r.get("inspectiondate")) for r in rows]
    dates = [d for d in dates if d]
    return {
        "hpd_open_violations": open_count,
        "hpd_total_violations": len(rows),
        "hpd_last_violation_date": max(dates) if dates else None,
        "hpd_detail": rows[:20],
    }


async def _fetch_bedbug_history(client: httpx.AsyncClient, address: str) -> dict:
    rows = await _socrata_get(client, "wz6d-d3jb.json", {
        "buildingaddress": address,
        "$limit": 50,
        "$order": "reportingyear DESC",
    })
    years = [int(r["reportingyear"]) for r in rows if r.get("reportingyear")]
    return {
        "bedbug_reports_count": len(rows),
        "bedbug_last_year": max(years) if years else None,
        "bedbug_detail": rows[:10],
    }


async def _fetch_311_complaints(client: httpx.AsyncClient, address: str) -> dict:
    complaint_types = "HEAT/HOT WATER,NOISE - RESIDENTIAL,RODENT,ELEVATOR,MOLD,PLUMBING"
    rows = await _socrata_get(client, "erm2-nwe9.json", {
        "incident_address": address,
        "$where": f"complaint_type in({','.join(repr(t) for t in complaint_types.split(','))})",
        "$limit": 200,
        "$order": "created_date DESC",
    })
    dates = [_parse_date(r.get("created_date")) for r in rows]
    dates = [d for d in dates if d]
    return {
        "complaints_311_count": len(rows),
        "complaints_311_last_date": max(dates) if dates else None,
        "complaints_311_detail": rows[:20],
    }


async def _fetch_pluto(client: httpx.AsyncClient, address: str) -> dict:
    rows = await _socrata_get(client, "64uk-42ks.json", {
        "$where": f"address='{address}'",
        "$limit": 1,
    })
    if not rows:
        return {}
    row = rows[0]
    return {
        "building_class": row.get("bldgclass"),
        "land_use": row.get("landuse"),
        "total_units": int(row["unitstotal"]) if row.get("unitstotal") else None,
    }


async def enrich_all_listings(session: AsyncSession) -> None:
    result = await session.execute(select(Listing).where(Listing.is_active == True))
    listings = list(result.scalars().all())
    logger.info("Enriching %d active listings", len(listings))

    async with httpx.AsyncClient() as client:
        for listing in listings:
            await _enrich_listing(client, listing, session)

    await session.commit()


async def _enrich_listing(
    client: httpx.AsyncClient, listing: Listing, session: AsyncSession
) -> None:
    addr = listing.canonical_address

    result = await session.execute(
        select(BuildingEnrichment).where(BuildingEnrichment.canonical_address == addr)
    )
    existing = result.scalar_one_or_none()

    if existing:
        age = datetime.now(timezone.utc) - existing.enriched_at.replace(tzinfo=timezone.utc)
        if age < timedelta(days=_CACHE_TTL_DAYS):
            return

    import asyncio
    hpd, bedbug, complaints, pluto = await asyncio.gather(
        _fetch_hpd_violations(client, addr),
        _fetch_bedbug_history(client, addr),
        _fetch_311_complaints(client, addr),
        _fetch_pluto(client, addr),
    )

    if existing is None:
        existing = BuildingEnrichment(canonical_address=addr)
        session.add(existing)

    existing.hpd_open_violations = hpd.get("hpd_open_violations", 0)
    existing.hpd_total_violations = hpd.get("hpd_total_violations", 0)
    existing.hpd_last_violation_date = hpd.get("hpd_last_violation_date")
    existing.hpd_detail = hpd.get("hpd_detail", [])
    existing.bedbug_reports_count = bedbug.get("bedbug_reports_count", 0)
    existing.bedbug_last_year = bedbug.get("bedbug_last_year")
    existing.bedbug_detail = bedbug.get("bedbug_detail", [])
    existing.complaints_311_count = complaints.get("complaints_311_count", 0)
    existing.complaints_311_last_date = complaints.get("complaints_311_last_date")
    existing.complaints_311_detail = complaints.get("complaints_311_detail", [])
    if pluto:
        existing.building_class = pluto.get("building_class")
        existing.land_use = pluto.get("land_use")
        existing.total_units = pluto.get("total_units")
    existing.enriched_at = datetime.now(timezone.utc)
