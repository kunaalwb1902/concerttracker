from __future__ import annotations

import re

from app.core.config import Settings
from app.core.http import HttpClient


class TicketmasterClient:
    BASE_URL = "https://app.ticketmaster.com/discovery/v2/events.json"
    ATTRACTIONS_URL = "https://app.ticketmaster.com/discovery/v2/attractions.json"

    def __init__(self, settings: Settings, http_client: HttpClient | None = None) -> None:
        self.settings = settings
        self.http_client = http_client or HttpClient()

    def search_artist_events(self, artist_name: str, country_code: str = "US") -> list[dict]:
        resolution = self.resolve_artist_events(artist_name, country_code=country_code)
        if resolution["matched_attraction_id"]:
            return resolution["events"]
        response = self.http_client.get(
            self.BASE_URL,
            params={
                "apikey": self.settings.ticketmaster_api_key,
                "keyword": artist_name,
                "countryCode": country_code,
                "classificationName": "music",
                "size": 25,
                "sort": "date,asc",
            },
        )
        return response.json().get("_embedded", {}).get("events", [])

    def resolve_artist_events(self, artist_name: str, country_code: str = "US") -> dict:
        attractions = self.search_attractions(artist_name)
        attraction = self.pick_best_attraction(artist_name, attractions)
        events: list[dict] = []
        if attraction and attraction.get("id"):
            events = self.search_events_by_attraction_id(attraction["id"], country_code=country_code)
        return {
            "attractions": attractions,
            "matched_attraction": attraction,
            "matched_attraction_id": attraction.get("id") if attraction else None,
            "events": events,
        }

    def search_attractions(self, artist_name: str) -> list[dict]:
        response = self.http_client.get(
            self.ATTRACTIONS_URL,
            params={
                "apikey": self.settings.ticketmaster_api_key,
                "keyword": artist_name,
                "size": 10,
                "sort": "name,asc",
            },
        )
        return response.json().get("_embedded", {}).get("attractions", [])

    def search_events_by_attraction_id(self, attraction_id: str, country_code: str = "US") -> list[dict]:
        response = self.http_client.get(
            self.BASE_URL,
            params={
                "apikey": self.settings.ticketmaster_api_key,
                "attractionId": attraction_id,
                "countryCode": country_code,
                "classificationName": "music",
                "size": 50,
                "sort": "date,asc",
            },
        )
        return response.json().get("_embedded", {}).get("events", [])

    @staticmethod
    def pick_best_attraction_id(artist_name: str, attractions: list[dict]) -> str | None:
        attraction = TicketmasterClient.pick_best_attraction(artist_name, attractions)
        return attraction.get("id") if attraction else None

    @staticmethod
    def pick_best_attraction(artist_name: str, attractions: list[dict]) -> dict | None:
        if not attractions:
            return None

        target = TicketmasterClient._normalize_name(artist_name)
        best_match: dict | None = None
        best_score = -1

        for attraction in attractions:
            name = attraction.get("name", "")
            normalized = TicketmasterClient._normalize_name(name)
            score = 0
            if normalized == target:
                score += 100
            elif target in normalized or normalized in target:
                score += 40
            if TicketmasterClient._is_music_attraction(attraction):
                score += 20
            if attraction.get("upcomingEvents", {}).get("_total", 0):
                score += 10
            if score > best_score:
                best_score = score
                best_match = dict(attraction)
                best_match["_debug_score"] = score

        return best_match

    @staticmethod
    def _normalize_name(value: str) -> str:
        normalized = value.lower().strip()
        normalized = normalized.replace("&", "and")
        normalized = re.sub(r"[^a-z0-9]+", " ", normalized)
        return re.sub(r"\s+", " ", normalized).strip()

    @staticmethod
    def _is_music_attraction(attraction: dict) -> bool:
        for classification in attraction.get("classifications", []):
            segment = (classification.get("segment") or {}).get("name", "")
            if segment.lower() == "music":
                return True
        return False
