from __future__ import annotations

import base64
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

from app.core.config import Settings
from app.core.http import HttpClient


class SpotifyClient:
    AUTH_URL = "https://accounts.spotify.com/authorize"
    TOKEN_URL = "https://accounts.spotify.com/api/token"
    API_BASE = "https://api.spotify.com/v1"

    def __init__(self, settings: Settings, http_client: HttpClient | None = None) -> None:
        self.settings = settings
        self.http_client = http_client or HttpClient()

    def build_authorize_url(self, state: str = "concert-tracker") -> str:
        query = urlencode(
            {
                "client_id": self.settings.spotify_client_id,
                "response_type": "code",
                "redirect_uri": self.settings.spotify_redirect_uri,
                "scope": "user-follow-read user-top-read user-read-recently-played",
                "state": state,
            }
        )
        return f"{self.AUTH_URL}?{query}"

    def exchange_code(self, code: str) -> dict:
        auth = base64.b64encode(
            f"{self.settings.spotify_client_id}:{self.settings.spotify_client_secret}".encode("utf-8")
        ).decode("utf-8")
        response = self.http_client.post(
            self.TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": self.settings.spotify_redirect_uri,
            },
            headers={"Authorization": f"Basic {auth}"},
        )
        payload = response.json()
        expires_in = int(payload.get("expires_in", 3600))
        payload["expires_at"] = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
        return payload

    def refresh_token(self, refresh_token: str) -> dict:
        auth = base64.b64encode(
            f"{self.settings.spotify_client_id}:{self.settings.spotify_client_secret}".encode("utf-8")
        ).decode("utf-8")
        response = self.http_client.post(
            self.TOKEN_URL,
            data={"grant_type": "refresh_token", "refresh_token": refresh_token},
            headers={"Authorization": f"Basic {auth}"},
        )
        payload = response.json()
        expires_in = int(payload.get("expires_in", 3600))
        payload["expires_at"] = datetime.now(timezone.utc) + timedelta(seconds=expires_in)
        return payload

    def fetch_followed_artists(self, access_token: str, limit: int = 10) -> list[dict]:
        response = self.http_client.get(
            f"{self.API_BASE}/me/following",
            params={"type": "artist", "limit": min(limit, 50)},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        return response.json().get("artists", {}).get("items", [])

    def fetch_top_artists(self, access_token: str, limit: int = 10) -> list[dict]:
        response = self.http_client.get(
            f"{self.API_BASE}/me/top/artists",
            params={"limit": min(limit, 50), "time_range": "medium_term"},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        return response.json().get("items", [])

    def fetch_recent_artists(self, access_token: str, limit: int = 10) -> list[dict]:
        response = self.http_client.get(
            f"{self.API_BASE}/me/player/recently-played",
            params={"limit": min(max(limit * 3, 10), 50)},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        seen: dict[str, dict] = {}
        for item in response.json().get("items", []):
            artist = (item.get("track") or {}).get("artists", [{}])[0]
            if artist.get("id"):
                seen.setdefault(artist["id"], artist)
            if len(seen) >= limit:
                break
        return list(seen.values())[:limit]

    def search_artists(self, access_token: str, query: str, limit: int = 5) -> list[dict]:
        response = self.http_client.get(
            f"{self.API_BASE}/search",
            params={
                "q": query,
                "type": "artist",
                "limit": min(max(limit, 1), 10),
            },
            headers={"Authorization": f"Bearer {access_token}"},
        )
        return response.json().get("artists", {}).get("items", [])
