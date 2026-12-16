from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.event import Event, PresaleMetadata
from app.models.price_snapshot import PriceSnapshot
from app.services.types import DiscoveredEvent, PresaleWindow


class EventRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_events(self, limit: int = 100) -> list[Event]:
        return list(
            self.db.scalars(
                select(Event)
                .where(Event.is_hidden.is_(False))
                .order_by(Event.is_favorite.desc(), Event.event_datetime.asc())
                .limit(limit)
            )
        )

    def list_upcoming_visible_events(self, *, now: datetime, limit: int = 50) -> list[Event]:
        return list(
            self.db.scalars(
                select(Event)
                .where(
                    Event.is_hidden.is_(False),
                    Event.event_datetime >= now,
                )
                .order_by(Event.is_favorite.desc(), Event.event_datetime.asc())
                .limit(limit)
            )
        )

    def get_by_id(self, event_id: int) -> Event | None:
        return self.db.scalar(select(Event).where(Event.id == event_id))

    def get_by_dedupe_key(self, dedupe_key: str) -> Event | None:
        return self.db.scalar(select(Event).where(Event.dedupe_key == dedupe_key))

    def upsert_event(self, discovered: DiscoveredEvent) -> tuple[Event, bool]:
        observed_at = datetime.utcnow()
        event = self.get_by_dedupe_key(discovered.dedupe_key)
        created = False
        if not event:
            created = True
            event = Event(
                artist_id=discovered.artist_id,
                provider=discovered.provider,
                provider_event_id=discovered.provider_event_id,
                dedupe_key=discovered.dedupe_key,
                artist_name=discovered.artist_name,
                title=discovered.title,
                city=discovered.city,
                region=discovered.region,
                country=discovered.country,
                venue=discovered.venue,
                event_datetime=discovered.event_datetime,
                presale_datetime=discovered.presale_datetime,
                general_sale_datetime=discovered.general_sale_datetime,
                presale_type=discovered.presale_type,
                min_price=discovered.min_price,
                max_price=discovered.max_price,
                price_currency=discovered.price_currency,
                price_fees_known=discovered.price_fees_known,
                price_last_updated=datetime.utcnow() if discovered.min_price is not None or discovered.max_price is not None else None,
                ticket_url=discovered.ticket_url,
                is_festival=discovered.is_festival,
                raw_payload=discovered.raw_payload,
                last_observed_at=observed_at,
            )
            self.db.add(event)
            self.db.flush()
        else:
            event.provider_event_id = discovered.provider_event_id or event.provider_event_id
            event.presale_datetime = discovered.presale_datetime or event.presale_datetime
            event.general_sale_datetime = discovered.general_sale_datetime or event.general_sale_datetime
            event.presale_type = discovered.presale_type if discovered.presale_type != event.presale_type else event.presale_type
            if discovered.min_price is not None or discovered.max_price is not None:
                event.min_price = discovered.min_price
                event.max_price = discovered.max_price
                event.price_currency = discovered.price_currency
                event.price_fees_known = discovered.price_fees_known
                event.price_last_updated = datetime.utcnow()
            event.ticket_url = discovered.ticket_url or event.ticket_url
            event.raw_payload = discovered.raw_payload or event.raw_payload
            event.is_festival = discovered.is_festival
            event.last_observed_at = observed_at
        return event, created

    def update_preferences(
        self,
        event: Event,
        *,
        is_favorite: bool | None = None,
        is_hidden: bool | None = None,
    ) -> Event:
        if is_favorite is not None:
            event.is_favorite = is_favorite
        if is_hidden is not None:
            event.is_hidden = is_hidden
        return event

    def create_price_snapshot(
        self,
        *,
        event_id: int,
        source: str,
        min_price: float | None,
        max_price: float | None,
        currency: str | None,
        fees_known: bool,
        listing_url: str | None,
        captured_at: datetime,
    ) -> PriceSnapshot:
        snapshot = PriceSnapshot(
            event_id=event_id,
            source=source,
            min_price=min_price,
            max_price=max_price,
            currency=currency,
            fees_known=fees_known,
            listing_url=listing_url,
            captured_at=captured_at,
        )
        self.db.add(snapshot)
        return snapshot

    def latest_price_snapshots_for_events(self, event_ids: list[int]) -> dict[int, list[PriceSnapshot]]:
        if not event_ids:
            return {}
        snapshots = list(
            self.db.scalars(
                select(PriceSnapshot)
                .where(PriceSnapshot.event_id.in_(event_ids))
                .order_by(PriceSnapshot.event_id.asc(), PriceSnapshot.captured_at.desc())
            )
        )
        grouped: dict[int, list[PriceSnapshot]] = {}
        seen_sources: set[tuple[int, str]] = set()
        for snapshot in snapshots:
            key = (snapshot.event_id, snapshot.source)
            if key in seen_sources:
                continue
            seen_sources.add(key)
            grouped.setdefault(snapshot.event_id, []).append(snapshot)
        return grouped

    def replace_presales(self, event_id: int, presales: list[PresaleWindow]) -> None:
        for row in list(self.db.scalars(select(PresaleMetadata).where(PresaleMetadata.event_id == event_id))):
            self.db.delete(row)
        for item in presales:
            self.db.add(
                PresaleMetadata(
                    event_id=event_id,
                    sale_type=item.sale_type,
                    starts_at=item.starts_at,
                    ends_at=item.ends_at,
                    access_notes=item.access_notes,
                    confidence=item.confidence,
                    source_reference=item.source_reference,
                )
            )
