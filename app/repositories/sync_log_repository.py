from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.sync_log import SyncLog


class SyncLogRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create(
        self,
        *,
        started_at,
        finished_at,
        imported_artists: int,
        artists_processed: int,
        discovered_events: int,
        scheduled_reminders: int,
        queued_follow_ups: int,
        due_follow_ups: int,
        digest_events: int,
        error_count: int,
        status: str,
        error_summary: str | None,
    ) -> SyncLog:
        record = SyncLog(
            started_at=started_at,
            finished_at=finished_at,
            imported_artists=imported_artists,
            artists_processed=artists_processed,
            discovered_events=discovered_events,
            scheduled_reminders=scheduled_reminders,
            queued_follow_ups=queued_follow_ups,
            due_follow_ups=due_follow_ups,
            digest_events=digest_events,
            error_count=error_count,
            status=status,
            error_summary=error_summary,
        )
        self.db.add(record)
        return record

    def list_recent(self, limit: int = 10) -> list[SyncLog]:
        return list(self.db.scalars(select(SyncLog).order_by(SyncLog.started_at.desc()).limit(limit)))

    def latest(self) -> SyncLog | None:
        return self.db.scalar(select(SyncLog).order_by(SyncLog.started_at.desc()).limit(1))
