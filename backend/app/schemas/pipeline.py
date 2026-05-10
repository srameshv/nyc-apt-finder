from datetime import datetime
from uuid import UUID

from pydantic import BaseModel


class PipelineEntryOut(BaseModel):
    id: UUID
    listing_id: UUID
    stage: str
    decision: str | None
    notes: str | None
    contacted_at: datetime | None
    tour_scheduled_at: datetime | None
    decided_at: datetime | None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class PipelineEntryUpdate(BaseModel):
    stage: str | None = None
    decision: str | None = None
    notes: str | None = None
    contacted_at: datetime | None = None
    tour_scheduled_at: datetime | None = None
    decided_at: datetime | None = None
