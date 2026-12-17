from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.agents.notification_agent import NotificationAgent
from app.core.config import get_settings
from app.models.event import Event
from app.repositories.event_repository import EventRepository
from app.schemas.event import EventResponse
from app.schemas.event_update import EventUpdate
from app.schemas.price_snapshot import EventPriceSourceResponse


router = APIRouter()


@router.get("", response_model=list[EventResponse])
def list_events(limit: int = Query(default=100, le=500), db: Session = Depends(get_db)) -> list[EventResponse]:
    repository = EventRepository(db)
    events = repository.list_events(limit=limit)
    latest_snapshots = repository.latest_price_snapshots_for_events([event.id for event in events])
    return [
        _serialize_event(
            event,
            latest_snapshots.get(event.id, []),
        )
        for event in events
    ]


@router.patch("/{event_id}", response_model=EventResponse)
def update_event(event_id: int, payload: EventUpdate, db: Session = Depends(get_db)) -> EventResponse:
    repository = EventRepository(db)
    event = repository.get_by_id(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found.")
    repository.update_preferences(event, is_favorite=payload.is_favorite, is_hidden=payload.is_hidden)
    db.commit()
    db.refresh(event)
    return _serialize_event(
        event,
        repository.latest_price_snapshots_for_events([event.id]).get(event.id, []),
    )


def _serialize_event(
    event: Event,
    snapshots,
) -> EventResponse:
    best_snapshot = _best_snapshot_for_event(snapshots)
    return EventResponse(
        id=event.id,
        artist_name=event.artist_name,
        title=event.title,
        provider=event.provider,
        city=event.city,
        region=event.region,
        country=event.country,
        venue=event.venue,
        travel_scope=event.artist.travel_scope.value if event.artist else None,
        event_datetime=event.event_datetime,
        presale_datetime=event.presale_datetime,
        general_sale_datetime=event.general_sale_datetime,
        presale_type=event.presale_type,
        min_price=event.min_price,
        max_price=event.max_price,
        price_currency=event.price_currency,
        price_fees_known=event.price_fees_known,
        price_last_updated=event.price_last_updated,
        best_price_source=best_snapshot.source if best_snapshot else None,
        best_min_price=best_snapshot.min_price if best_snapshot else event.min_price,
        best_max_price=best_snapshot.max_price if best_snapshot else event.max_price,
        latest_prices=[
            EventPriceSourceResponse(
                source=snapshot.source,
                min_price=snapshot.min_price,
                max_price=snapshot.max_price,
                currency=snapshot.currency,
                fees_known=snapshot.fees_known,
                listing_url=snapshot.listing_url,
                captured_at=snapshot.captured_at,
            )
            for snapshot in snapshots
        ],
        marketplace_links=[],
        ticket_url=event.ticket_url,
        is_festival=event.is_festival,
        is_hidden=event.is_hidden,
        is_favorite=event.is_favorite,
    )


@router.post("/{event_id}/reminders")
def schedule_event_reminders(event_id: int, db: Session = Depends(get_db)) -> dict[str, object]:
    event = EventRepository(db).get_by_id(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found.")
    scheduled = NotificationAgent(db, get_settings()).schedule_event_notifications(event)
    db.commit()
    return {"status": "scheduled", "scheduled": scheduled}

@router.delete("/{event_id}")
def hide_event(event_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    repository = EventRepository(db)
    event = repository.get_by_id(event_id)
    if not event:
        raise HTTPException(status_code=404, detail="Event not found.")
    repository.update_preferences(event, is_hidden=True, is_favorite=False)
    db.commit()
    return {"status": "hidden"}


def _best_snapshot_for_event(snapshots):
    priced = [snapshot for snapshot in snapshots if snapshot.min_price is not None]
    if not priced:
        return None
    return min(priced, key=lambda snapshot: snapshot.min_price)
