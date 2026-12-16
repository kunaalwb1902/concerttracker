from __future__ import annotations

from urllib.parse import quote

from app.core.config import Settings
from app.core.http import HttpClient


class SongkickClient:
    SEARCH_URL = "https://api.songkick.com/api/3.0/search/artists.json"
    CALENDAR_URL = "https://api.songkick.com/api/3.0/artists/{artist_id}/calendar.json"

    def __init__(self, settings: Settings, http_client: HttpClient | None = None) -> None:
        self.settings = settings
        self.http_client = http_client or HttpClient()

    def search_artist_events(self, artist_name: str) -> list[dict]:
        search_response = self.http_client.get(
            self.SEARCH_URL,
            params={"apikey": self.settings.songkick_api_key, "query": artist_name},
        )
        artists = search_response.json().get("resultsPage", {}).get("results", {}).get("artist", [])
        if not artists:
            return []
        artist_id = artists[0]["id"]
        response = self.http_client.get(
            self.CALENDAR_URL.format(artist_id=artist_id),
            params={"apikey": self.settings.songkick_api_key},
        )
        return response.json().get("resultsPage", {}).get("results", {}).get("event", [])
