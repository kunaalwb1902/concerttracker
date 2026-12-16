from __future__ import annotations

from urllib.parse import quote_plus

import json
import re

from bs4 import BeautifulSoup

from app.core.config import Settings
from app.core.http import HttpClient


class LiveNationClient:
    def __init__(self, settings: Settings, http_client: HttpClient | None = None) -> None:
        self.settings = settings
        self.http_client = http_client or HttpClient(user_agent=settings.live_nation_user_agent)

    def search_artist_events(self, artist_name: str) -> list[dict]:
        response = self.http_client.get(f"https://www.livenation.com/search/{quote_plus(artist_name)}")
        soup = BeautifulSoup(response.text, "html.parser")
        cards: list[dict] = []
        for link in soup.select("a[href*='/event/']"):
            title = link.get_text(" ", strip=True)
            if not title:
                continue
            url = f"https://www.livenation.com{link.get('href')}"
            cards.append(self._fetch_event_details(url, fallback_title=title))
        return cards

    def _fetch_event_details(self, url: str, fallback_title: str) -> dict:
        response = self.http_client.get(url)
        soup = BeautifulSoup(response.text, "html.parser")
        script = soup.find("script", attrs={"type": "application/ld+json"})
        if script and script.string:
            try:
                payload = json.loads(script.string)
                location = payload.get("location") or {}
                address = location.get("address") or {}
                offers = payload.get("offers") or {}
                return {
                    "title": payload.get("name", fallback_title),
                    "url": url,
                    "venue": {"name": location.get("name")},
                    "city": address.get("addressLocality"),
                    "region": address.get("addressRegion"),
                    "country": address.get("addressCountry"),
                    "datetime": payload.get("startDate"),
                    "offers": offers if isinstance(offers, dict) else {},
                }
            except (json.JSONDecodeError, AttributeError):
                pass

        text = soup.get_text(" ", strip=True)
        datetime_match = re.search(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}", text)
        return {
            "title": fallback_title,
            "url": url,
            "venue": {"name": "Unknown venue"},
            "city": None,
            "region": None,
            "country": "US",
            "datetime": datetime_match.group(0) if datetime_match else None,
            "offers": {},
        }
