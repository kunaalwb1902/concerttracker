from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone

from app.models.artist import Artist
from app.models.enums import ArtistTier, PresaleType, TravelScope
from app.services.types import PresaleWindow


CALIFORNIA_ALIASES = {"CA", "California"}
BAY_AREA_CITIES = {
    "san francisco",
    "oakland",
    "san jose",
    "berkeley",
    "stanford",
    "palo alto",
}
CARD_KEYWORDS = {"amex", "visa", "mastercard", "citi", "capital one"}
ARTIST_KEYWORDS = {"artist", "verified fan", "spotify fans first"}
VENUE_KEYWORDS = {"venue", "local presale"}
FAN_CLUB_KEYWORDS = {"fan club", "membership", "subscriber"}


def build_dedupe_key(*, artist_name: str, venue: str, city: str, event_datetime: datetime) -> str:
    normalized = "|".join(
        [
            artist_name.strip().lower(),
            venue.strip().lower(),
            city.strip().lower(),
            event_datetime.isoformat(),
        ]
    )
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:32]


def should_track_artist_in_region(
    artist: Artist,
    city: str | None,
    region: str | None,
    country: str | None = None,
) -> bool:
    # Keep the older three-argument helper shape working for callers that
    # passed (city, country) before region was added explicitly.
    if country is None and artist.tier == ArtistTier.TIER1 and artist.travel_scope == TravelScope.US_WIDE:
        country = region
    if artist.tier == ArtistTier.TIER1 and artist.travel_scope == TravelScope.US_WIDE:
        return country in {None, "US", "USA", "United States"}
    if artist.travel_scope == TravelScope.BAY_AREA:
        return (city or "").strip().lower() in BAY_AREA_CITIES
    return region in CALIFORNIA_ALIASES


def looks_like_festival(title: str, venue: str) -> bool:
    haystack = f"{title} {venue}".lower()
    return "festival" in haystack


def infer_presale_type(text: str | None) -> PresaleType:
    haystack = (text or "").lower()
    if any(keyword in haystack for keyword in CARD_KEYWORDS):
        return PresaleType.CARD
    if any(keyword in haystack for keyword in FAN_CLUB_KEYWORDS):
        return PresaleType.FAN_CLUB
    if any(keyword in haystack for keyword in VENUE_KEYWORDS):
        return PresaleType.VENUE
    if any(keyword in haystack for keyword in ARTIST_KEYWORDS):
        return PresaleType.ARTIST
    if "general sale" in haystack or "public on sale" in haystack:
        return PresaleType.GENERAL
    return PresaleType.UNKNOWN


def utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def ensure_utc_naive(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    cleaned = value.replace("Z", "+00:00")
    try:
        return ensure_utc_naive(datetime.fromisoformat(cleaned))
    except ValueError:
        return None


def extract_presale_windows(text: str, source_reference: str | None = None) -> list[PresaleWindow]:
    windows: list[PresaleWindow] = []
    pattern = re.compile(
        r"(?P<label>artist presale|venue presale|fan club presale|credit card presale|general sale)[^0-9]*(?P<date>\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}(?::\d{2})?)",
        re.IGNORECASE,
    )
    for match in pattern.finditer(text):
        starts_at = parse_datetime(match.group("date").replace(" ", "T"))
        if not starts_at:
            continue
        windows.append(
            PresaleWindow(
                sale_type=infer_presale_type(match.group("label")),
                starts_at=starts_at,
                confidence="low",
                source_reference=source_reference,
            )
        )
    return windows
