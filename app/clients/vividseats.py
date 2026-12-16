from __future__ import annotations

from urllib.parse import quote_plus

from app.models.event import Event


class VividSeatsClient:
    def build_search_url(self, event: Event) -> str:
        query_parts = [event.artist_name]
        if event.city:
            query_parts.append(event.city)
        if event.event_datetime:
            query_parts.append(str(event.event_datetime.date()))
        query = f"site:vividseats.com {' '.join(query_parts)} tickets"
        return f"https://www.google.com/search?q={quote_plus(query)}"
