from datetime import date
from decimal import Decimal
from uuid import UUID

from pydantic import BaseModel, EmailStr, field_validator


class PreferencesOut(BaseModel):
    id: UUID
    user_id: str
    max_price: int | None
    min_beds: Decimal
    neighborhoods: list
    required_amenities: list
    move_in_date: date | None
    move_in_flexibility_days: int
    weight_price: int
    weight_neighborhood: int
    weight_amenities: int
    weight_building_quality: int
    weight_move_in_date: int
    email: str | None
    digest_enabled: bool

    model_config = {"from_attributes": True}


class PreferencesUpdate(BaseModel):
    max_price: int | None = None
    min_beds: Decimal | None = None
    neighborhoods: list[str] | None = None
    required_amenities: list[str] | None = None
    move_in_date: date | None = None
    move_in_flexibility_days: int | None = None
    weight_price: int | None = None
    weight_neighborhood: int | None = None
    weight_amenities: int | None = None
    weight_building_quality: int | None = None
    weight_move_in_date: int | None = None
    email: str | None = None
    digest_enabled: bool | None = None

    @field_validator("weight_price", "weight_neighborhood", "weight_amenities",
                     "weight_building_quality", "weight_move_in_date", mode="before")
    @classmethod
    def weight_range(cls, v: int | None) -> int | None:
        if v is not None and not (0 <= v <= 100):
            raise ValueError("Weight must be between 0 and 100")
        return v
