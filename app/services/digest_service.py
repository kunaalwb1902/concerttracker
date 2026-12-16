from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.event import Event


class DigestService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def build_daily_digest(self, now: datetime) -> tuple[str, int]:
        window_start = now - timedelta(days=1)
        new_events = list(self.db.scalars(select(Event).where(Event.created_at >= window_start)))
        presales_soon = list(
            self.db.scalars(
                select(Event).where(
                    Event.presale_datetime.is_not(None),
                    Event.presale_datetime >= now,
                    Event.presale_datetime <= now + timedelta(days=2),
                )
            )
        )
        on_sale_today = list(
            self.db.scalars(
                select(Event).where(
                    Event.general_sale_datetime.is_not(None),
                    Event.general_sale_datetime >= now,
                    Event.general_sale_datetime <= now + timedelta(days=1),
                )
            )
        )

        html = ["<h1>Concert Tracker Daily Digest</h1>"]
        html.append("<h2>Newly Announced Concerts</h2>")
        html.extend(f"<p>{event.artist_name} - {event.venue} ({event.city}) on {event.event_datetime}</p>" for event in new_events)
        html.append("<h2>Presales Opening Soon</h2>")
        html.extend(f"<p>{event.artist_name} presale at {event.presale_datetime}: {event.ticket_url}</p>" for event in presales_soon)
        html.append("<h2>Tickets On Sale Today</h2>")
        html.extend(f"<p>{event.artist_name} general sale at {event.general_sale_datetime}: {event.ticket_url}</p>" for event in on_sale_today)
        return "".join(html), len(new_events) + len(presales_soon) + len(on_sale_today)
