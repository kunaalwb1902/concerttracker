from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class SyncResponse(BaseModel):
    imported_artists: int
    artists_processed: int
    discovered_events: int
    scheduled_reminders: int
    digest_events: int
    queued_follow_ups: int
    due_follow_ups: int
    price_snapshots_added: int = 0
    seatgeek_events_checked: int = 0
    seatgeek_matches_found: int = 0
    pulse_items_created: int = 0
    error_count: int
    error_summary: Optional[str]
