from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import ChannelType, ReminderType
from app.models.reminder import ReminderJob


class ReminderRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def ensure_job(self, *, event_id: int | None, reminder_type: ReminderType, channel: ChannelType, scheduled_for: datetime) -> bool:
        existing = self.db.scalar(
            select(ReminderJob).where(
                ReminderJob.event_id == event_id,
                ReminderJob.reminder_type == reminder_type,
                ReminderJob.channel == channel,
                ReminderJob.scheduled_for == scheduled_for,
            )
        )
        if not existing:
            self.db.add(
                ReminderJob(
                    event_id=event_id,
                    reminder_type=reminder_type,
                    channel=channel,
                    scheduled_for=scheduled_for,
                )
            )
            return True
        return False

    def due_jobs(self, now: datetime) -> list[ReminderJob]:
        return list(
            self.db.scalars(
                select(ReminderJob).where(
                    ReminderJob.scheduled_for <= now,
                    ReminderJob.sent_at.is_(None),
                    ReminderJob.is_cancelled.is_(False),
                )
            )
        )
