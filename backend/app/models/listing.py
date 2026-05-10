import uuid
from datetime import date, datetime, timezone

from sqlalchemy import (
    Boolean, Column, Date, DateTime, Decimal, ForeignKey,
    Index, Integer, String, Text, UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import DeclarativeBase, relationship


def _now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class Listing(Base):
    __tablename__ = "listings"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_address = Column(Text, nullable=False)
    unit = Column(Text)
    latitude = Column(Decimal(10, 8))
    longitude = Column(Decimal(11, 8))
    neighborhood = Column(Text)
    borough = Column(Text)
    price = Column(Integer)
    beds = Column(Decimal(3, 1))
    baths = Column(Decimal(3, 1))
    sqft = Column(Integer)
    amenities = Column(JSONB, default=list)
    description = Column(Text)
    available_date = Column(Date)
    images = Column(JSONB, default=list)
    # PLUTO enrichment fields
    rent_stabilized = Column(Boolean)
    year_built = Column(Integer)
    floors = Column(Integer)
    # Lifecycle
    first_seen_at = Column(DateTime(timezone=True), default=_now)
    last_seen_at = Column(DateTime(timezone=True), default=_now)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=_now)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now)

    sources = relationship("ListingSource", back_populates="listing", cascade="all, delete-orphan")
    scores = relationship("ListingScore", back_populates="listing", cascade="all, delete-orphan")
    pipeline_entries = relationship("PipelineEntry", back_populates="listing", cascade="all, delete-orphan")

    __table_args__ = (
        Index("ix_listings_canonical_address", "canonical_address"),
        Index("ix_listings_neighborhood_price_beds", "neighborhood", "price", "beds"),
    )


class ListingSource(Base):
    __tablename__ = "listing_sources"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id = Column(UUID(as_uuid=True), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False)
    platform = Column(String(50), nullable=False)
    source_id = Column(Text)
    source_url = Column(Text, nullable=False, unique=True)
    raw_data = Column(JSONB)
    scraped_at = Column(DateTime(timezone=True), default=_now)

    listing = relationship("Listing", back_populates="sources")


class BuildingEnrichment(Base):
    __tablename__ = "building_enrichments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    canonical_address = Column(Text, nullable=False, unique=True)
    hpd_open_violations = Column(Integer, default=0)
    hpd_total_violations = Column(Integer, default=0)
    hpd_last_violation_date = Column(Date)
    hpd_detail = Column(JSONB, default=list)
    bedbug_reports_count = Column(Integer, default=0)
    bedbug_last_year = Column(Integer)
    bedbug_detail = Column(JSONB, default=list)
    complaints_311_count = Column(Integer, default=0)
    complaints_311_last_date = Column(Date)
    complaints_311_detail = Column(JSONB, default=list)
    # PLUTO building metadata
    building_class = Column(String(10))
    land_use = Column(String(50))
    total_units = Column(Integer)
    enriched_at = Column(DateTime(timezone=True), default=_now)


class UserPreferences(Base):
    __tablename__ = "user_preferences"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(Text, unique=True, nullable=False, default="default")
    max_price = Column(Integer)
    min_beds = Column(Decimal(3, 1), default=0)
    neighborhoods = Column(JSONB, default=list)
    required_amenities = Column(JSONB, default=list)
    move_in_date = Column(Date)
    move_in_flexibility_days = Column(Integer, default=14)
    weight_price = Column(Integer, default=30)
    weight_neighborhood = Column(Integer, default=25)
    weight_amenities = Column(Integer, default=20)
    weight_building_quality = Column(Integer, default=15)
    weight_move_in_date = Column(Integer, default=10)
    email = Column(Text)
    digest_enabled = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), default=_now)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now)


class ListingScore(Base):
    __tablename__ = "listing_scores"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id = Column(UUID(as_uuid=True), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Text, nullable=False, default="default")
    total_score = Column(Decimal(5, 2))
    price_score = Column(Decimal(5, 2))
    neighborhood_score = Column(Decimal(5, 2))
    amenities_score = Column(Decimal(5, 2))
    building_quality_score = Column(Decimal(5, 2))
    move_in_date_score = Column(Decimal(5, 2))
    computed_at = Column(DateTime(timezone=True), default=_now)

    listing = relationship("Listing", back_populates="scores")

    __table_args__ = (UniqueConstraint("listing_id", "user_id"),)


class PipelineEntry(Base):
    __tablename__ = "pipeline_entries"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    listing_id = Column(UUID(as_uuid=True), ForeignKey("listings.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Text, nullable=False, default="default")
    stage = Column(String(20), nullable=False, default="saved")
    decision = Column(String(10))
    notes = Column(Text)
    contacted_at = Column(DateTime(timezone=True))
    tour_scheduled_at = Column(DateTime(timezone=True))
    decided_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), default=_now)
    updated_at = Column(DateTime(timezone=True), default=_now, onupdate=_now)

    listing = relationship("Listing", back_populates="pipeline_entries")

    __table_args__ = (UniqueConstraint("listing_id", "user_id"),)
