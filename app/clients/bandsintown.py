from __future__ import annotations

from urllib.parse import quote

from app.core.config import Settings
from app.core.http import HttpClient


class BandsintownClient:
    BASE_URL = "https://rest.bandsintown.com/artists"

    def __init__(self, settings: Settings, http_client: HttpClient | None = None) -> None:
        self.settings = settings
        self.http_client = http_client or HttpClient()

    def search_artist_events(self, artist_name: str) -> list[dict]:
        encoded = quote(artist_name)
        response = self.http_client.get(
            f"{self.BASE_URL}/{encoded}/events",
            params={"app_id": self.settings.bandsintown_app_id},
        )
        return response.json() if isinstance(response.json(), list) else []
