from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.clients.seatgeek import SeatGeekClient
from app.core.config import Settings
from app.models.event import Event
from app.repositories.event_repository import EventRepository
from app.services.utils import utc_now_naive


@dataclass
class SeatGeekRefreshResult:
    configured: bool
    events_checked: int = 0
    matches_found: int = 0
    snapshots_created: int = 0
    errors: list[str] | None = None

    def as_dict(self) -> dict:
        return {
            "configured": self.configured,
            "events_checked": self.events_checked,
            "matches_found": self.matches_found,
            "snapshots_created": self.snapshots_created,
            "errors": self.errors or [],
        }


class PriceService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.events = EventRepository(db)
        self.seatgeek = SeatGeekClient(settings)

    def refresh_seatgeek_prices(self, *, limit: int = 50) -> SeatGeekRefreshResult:
        if not self.seatgeek.is_configured():
            return SeatGeekRefreshResult(configured=False, errors=["SeatGeek client ID is not configured."])

        now = utc_now_naive()
        result = SeatGeekRefreshResult(configured=True, errors=[])
        for event in self.events.list_upcoming_visible_events(now=now, limit=limit):
            result.events_checked += 1
            try:
                created = self._capture_seatgeek_snapshot(event, captured_at=now)
                if created:
                    result.matches_found += 1
                    result.snapshots_created += 1
            except Exception as exc:
                result.errors.append(f"{event.artist_name}: {exc}")
        self.db.commit()
        return result

    def refresh_seatgeek_price_for_event(self, event: Event) -> bool:
        if not self.seatgeek.is_configured():
            return False
        return self._capture_seatgeek_snapshot(event, captured_at=utc_now_naive())

    def _capture_seatgeek_snapshot(self, event: Event, *, captured_at) -> bool:
        match = self.seatgeek.match_event(event)
        if not match:
            return False

        stats = match.get("stats") or {}
        min_price = stats.get("lowest_price")
        max_price = stats.get("highest_price")
        listing_url = match.get("url")
        if min_price is None and max_price is None:
            return False

        self.events.create_price_snapshot(
            event_id=event.id,
            source="seatgeek",
            min_price=min_price,
            max_price=max_price,
            currency="USD",
            fees_known=True,
            listing_url=listing_url,
            captured_at=captured_at,
        )
        return True
