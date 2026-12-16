from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.pulse_item import PulseItem


class PulseRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def create_unique(
        self,
        *,
        fingerprint: str,
        kind: str,
        title: str,
        reason: str,
        priority: int,
        artist_id: int | None = None,
        event_id: int | None = None,
        action_url: str | None = None,
    ) -> tuple[PulseItem, bool]:
        existing = self.db.scalar(select(PulseItem).where(PulseItem.fingerprint == fingerprint))
        if existing:
            return existing, False
        item = PulseItem(
            fingerprint=fingerprint,
            kind=kind,
            title=title,
            reason=reason,
            priority=priority,
            artist_id=artist_id,
            event_id=event_id,
            action_url=action_url,
        )
        self.db.add(item)
        self.db.flush()
        return item, True

    def list_active(self, limit: int = 12) -> list[PulseItem]:
        return list(
            self.db.scalars(
                select(PulseItem)
                .where(PulseItem.dismissed_at.is_(None))
                .order_by(PulseItem.seen_at.is_(None).desc(), PulseItem.priority.desc(), PulseItem.created_at.desc())
                .limit(limit)
            )
        )

    def mark_seen(self, item: PulseItem) -> PulseItem:
        item.seen_at = item.seen_at or datetime.utcnow()
        return item

    def dismiss(self, item: PulseItem) -> PulseItem:
        item.dismissed_at = datetime.utcnow()
        return item
