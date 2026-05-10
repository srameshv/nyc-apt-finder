from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel


class ListingSourceOut(BaseModel):
    platform: str
    source_url: str
    source_id: str | None
    scraped_at: datetime

    model_config = {"from_attributes": True}


class ListingScoreOut(BaseModel):
    total_score: Decimal | None
    price_score: Decimal | None
    neighborhood_score: Decimal | None
    amenities_score: Decimal | None
    building_quality_score: Decimal | None
    move_in_date_score: Decimal | None
    computed_at: datetime

    model_config = {"from_attributes": True}


class BuildingEnrichmentOut(BaseModel):
    hpd_open_violations: int
    hpd_total_violations: int
    hpd_last_violation_date: date | None
    hpd_detail: list
    bedbug_reports_count: int
    bedbug_last_year: int | None
    bedbug_detail: list
    complaints_311_count: int
    complaints_311_last_date: date | None
    complaints_311_detail: list
    building_class: str | None
    land_use: str | None
    total_units: int | None
    enriched_at: datetime

    model_config = {"from_attributes": True}


class ListingOut(BaseModel):
    id: UUID
    canonical_address: str
    unit: str | None
    latitude: Decimal | None
    longitude: Decimal | None
    neighborhood: str | None
    borough: str | None
    price: int | None
    beds: Decimal | None
    baths: Decimal | None
    sqft: int | None
    amenities: list
    description: str | None
    available_date: date | None
    images: list
    rent_stabilized: bool | None
    year_built: int | None
    floors: int | None
    first_seen_at: datetime
    last_seen_at: datetime
    is_active: bool
    sources: list[ListingSourceOut] = []
    score: ListingScoreOut | None = None

    model_config = {"from_attributes": True}


class ListingListOut(BaseModel):
    id: UUID
    canonical_address: str
    unit: str | None
    neighborhood: str | None
    borough: str | None
    price: int | None
    beds: Decimal | None
    baths: Decimal | None
    sqft: int | None
    amenities: list
    available_date: date | None
    images: list
    rent_stabilized: bool | None
    first_seen_at: datetime
    score: ListingScoreOut | None = None

    model_config = {"from_attributes": True}
