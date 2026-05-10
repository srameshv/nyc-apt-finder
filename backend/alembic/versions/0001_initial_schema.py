"""initial schema

Revision ID: 0001
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "listings",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("canonical_address", sa.Text(), nullable=False),
        sa.Column("unit", sa.Text()),
        sa.Column("latitude", sa.Numeric(10, 8)),
        sa.Column("longitude", sa.Numeric(11, 8)),
        sa.Column("neighborhood", sa.Text()),
        sa.Column("borough", sa.Text()),
        sa.Column("price", sa.Integer()),
        sa.Column("beds", sa.Numeric(3, 1)),
        sa.Column("baths", sa.Numeric(3, 1)),
        sa.Column("sqft", sa.Integer()),
        sa.Column("amenities", postgresql.JSONB(), server_default="[]"),
        sa.Column("description", sa.Text()),
        sa.Column("available_date", sa.Date()),
        sa.Column("images", postgresql.JSONB(), server_default="[]"),
        sa.Column("rent_stabilized", sa.Boolean()),
        sa.Column("year_built", sa.Integer()),
        sa.Column("floors", sa.Integer()),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("is_active", sa.Boolean(), server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_listings_canonical_address", "listings", ["canonical_address"])
    op.create_index("ix_listings_neighborhood_price_beds", "listings", ["neighborhood", "price", "beds"])

    op.create_table(
        "listing_sources",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("listing_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("platform", sa.String(50), nullable=False),
        sa.Column("source_id", sa.Text()),
        sa.Column("source_url", sa.Text(), nullable=False, unique=True),
        sa.Column("raw_data", postgresql.JSONB()),
        sa.Column("scraped_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["listing_id"], ["listings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "building_enrichments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("canonical_address", sa.Text(), nullable=False, unique=True),
        sa.Column("hpd_open_violations", sa.Integer(), server_default="0"),
        sa.Column("hpd_total_violations", sa.Integer(), server_default="0"),
        sa.Column("hpd_last_violation_date", sa.Date()),
        sa.Column("hpd_detail", postgresql.JSONB(), server_default="[]"),
        sa.Column("bedbug_reports_count", sa.Integer(), server_default="0"),
        sa.Column("bedbug_last_year", sa.Integer()),
        sa.Column("bedbug_detail", postgresql.JSONB(), server_default="[]"),
        sa.Column("complaints_311_count", sa.Integer(), server_default="0"),
        sa.Column("complaints_311_last_date", sa.Date()),
        sa.Column("complaints_311_detail", postgresql.JSONB(), server_default="[]"),
        sa.Column("building_class", sa.String(10)),
        sa.Column("land_use", sa.String(50)),
        sa.Column("total_units", sa.Integer()),
        sa.Column("enriched_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "user_preferences",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("user_id", sa.Text(), nullable=False, unique=True),
        sa.Column("max_price", sa.Integer()),
        sa.Column("min_beds", sa.Numeric(3, 1), server_default="0"),
        sa.Column("neighborhoods", postgresql.JSONB(), server_default="[]"),
        sa.Column("required_amenities", postgresql.JSONB(), server_default="[]"),
        sa.Column("move_in_date", sa.Date()),
        sa.Column("move_in_flexibility_days", sa.Integer(), server_default="14"),
        sa.Column("weight_price", sa.Integer(), server_default="30"),
        sa.Column("weight_neighborhood", sa.Integer(), server_default="25"),
        sa.Column("weight_amenities", sa.Integer(), server_default="20"),
        sa.Column("weight_building_quality", sa.Integer(), server_default="15"),
        sa.Column("weight_move_in_date", sa.Integer(), server_default="10"),
        sa.Column("email", sa.Text()),
        sa.Column("digest_enabled", sa.Boolean(), server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "listing_scores",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("listing_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Text(), nullable=False, server_default="default"),
        sa.Column("total_score", sa.Numeric(5, 2)),
        sa.Column("price_score", sa.Numeric(5, 2)),
        sa.Column("neighborhood_score", sa.Numeric(5, 2)),
        sa.Column("amenities_score", sa.Numeric(5, 2)),
        sa.Column("building_quality_score", sa.Numeric(5, 2)),
        sa.Column("move_in_date_score", sa.Numeric(5, 2)),
        sa.Column("computed_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["listing_id"], ["listings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("listing_id", "user_id"),
    )

    op.create_table(
        "pipeline_entries",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("listing_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", sa.Text(), nullable=False, server_default="default"),
        sa.Column("stage", sa.String(20), nullable=False, server_default="saved"),
        sa.Column("decision", sa.String(10)),
        sa.Column("notes", sa.Text()),
        sa.Column("contacted_at", sa.DateTime(timezone=True)),
        sa.Column("tour_scheduled_at", sa.DateTime(timezone=True)),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.text("now()")),
        sa.ForeignKeyConstraint(["listing_id"], ["listings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("listing_id", "user_id"),
    )


def downgrade() -> None:
    op.drop_table("pipeline_entries")
    op.drop_table("listing_scores")
    op.drop_table("user_preferences")
    op.drop_table("building_enrichments")
    op.drop_table("listing_sources")
    op.drop_index("ix_listings_neighborhood_price_beds", "listings")
    op.drop_index("ix_listings_canonical_address", "listings")
    op.drop_table("listings")
