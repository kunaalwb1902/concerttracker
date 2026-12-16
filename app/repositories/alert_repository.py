from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.alert import AlertHistory
from app.models.enums import ChannelType, ReminderType


class AlertRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def already_sent(self, *, event_id: int | None, reminder_type: ReminderType, channel: ChannelType, recipient: str) -> bool:
        return (
            self.db.scalar(
                select(AlertHistory).where(
                    AlertHistory.event_id == event_id,
                    AlertHistory.reminder_type == reminder_type,
                    AlertHistory.channel == channel,
                    AlertHistory.recipient == recipient,
                )
            )
            is not None
        )

    def record(self, *, event_id: int | None, reminder_type: ReminderType, channel: ChannelType, recipient: str, delivery_id: str | None) -> None:
        self.db.add(
            AlertHistory(
                event_id=event_id,
                reminder_type=reminder_type,
                channel=channel,
                recipient=recipient,
                delivery_id=delivery_id,
            )
        )
