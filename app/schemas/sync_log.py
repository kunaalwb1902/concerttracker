from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class SyncLogResponse(BaseModel):
    id: int
    started_at: datetime
    finished_at: datetime
    imported_artists: int
    artists_processed: int
    discovered_events: int
    scheduled_reminders: int
    queued_follow_ups: int
    due_follow_ups: int
    digest_events: int
    error_count: int
    status: str
    error_summary: Optional[str]

    model_config = ConfigDict(from_attributes=True)
