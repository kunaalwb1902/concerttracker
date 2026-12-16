from __future__ import annotations

import re
from urllib.parse import quote_plus

from app.core.config import Settings
from app.core.http import HttpClient
from app.models.event import Event
from app.services.utils import ensure_utc_naive, parse_datetime


class SeatGeekClient:
    BASE_URL = "https://api.seatgeek.com/2/events"

    def __init__(self, settings: Settings, http_client: HttpClient | None = None) -> None:
        self.settings = settings
        self.http_client = http_client or HttpClient()

    def is_configured(self) -> bool:
        return bool(self.settings.seatgeek_client_id)

    def search_events(self, query: str, *, per_page: int = 20) -> list[dict]:
        params = {
            "q": query,
            "per_page": min(max(per_page, 1), 25),
            "listing_count.gt": 0,
            "taxonomies.name": "concert",
        }
        if not self.settings.seatgeek_client_id:
            return []
        params["client_id"] = self.settings.seatgeek_client_id
        if self.settings.seatgeek_client_secret:
            params["client_secret"] = self.settings.seatgeek_client_secret
        response = self.http_client.get(self.BASE_URL, params=params)
        return response.json().get("events", [])

    def match_event(self, event: Event) -> dict | None:
        candidates = self.search_events(self._build_event_query(event), per_page=25)
        if not candidates:
            candidates = self.search_events(event.artist_name, per_page=25)
        if not candidates:
            return None

        target_title = self._normalize(event.title)
        target_artist = self._normalize(event.artist_name)
        target_city = self._normalize(event.city)
        target_date = ensure_utc_naive(event.event_datetime)

        best_candidate: dict | None = None
        best_score = -1

        for candidate in candidates:
            score = 0
            candidate_title = self._normalize(candidate.get("title", ""))
            candidate_short_title = self._normalize(candidate.get("short_title", ""))
            candidate_city = self._normalize((candidate.get("venue") or {}).get("city", ""))
            candidate_datetime = parse_datetime(candidate.get("datetime_utc") or candidate.get("datetime_local"))
            performer_names = [
                self._normalize(performer.get("name", ""))
                for performer in candidate.get("performers", [])
            ]

            if target_artist in candidate_title or target_artist in candidate_short_title:
                score += 50
            if any(target_artist == name or target_artist in name for name in performer_names):
                score += 40
            if target_title and (target_title == candidate_title or target_title == candidate_short_title):
                score += 35
            if target_city and candidate_city == target_city:
                score += 20
            if target_date and candidate_datetime and target_date.date() == candidate_datetime.date():
                score += 25
            if candidate.get("stats", {}).get("lowest_price") is not None:
                score += 10

            if score > best_score:
                best_score = score
                best_candidate = candidate

        return best_candidate if best_score >= 50 else None

    def build_search_url(self, event: Event) -> str:
        query = f"site:seatgeek.com {self._build_event_query(event)} tickets"
        return f"https://www.google.com/search?q={quote_plus(query)}"

    @staticmethod
    def _build_event_query(event: Event) -> str:
        query_parts = [event.artist_name]
        if event.city:
            query_parts.append(event.city)
        if event.event_datetime:
            query_parts.append(str(event.event_datetime.date()))
        return " ".join(query_parts)

    @staticmethod
    def _normalize(value: str) -> str:
        cleaned = value.lower().strip()
        cleaned = cleaned.replace("&", "and")
        cleaned = re.sub(r"[^a-z0-9]+", " ", cleaned)
        return re.sub(r"\s+", " ", cleaned).strip()
