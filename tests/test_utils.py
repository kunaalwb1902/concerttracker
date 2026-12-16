from datetime import datetime

from app.models.artist import Artist
from app.models.enums import ArtistTier, PresaleType, TravelScope
from app.services.utils import build_dedupe_key, infer_presale_type, should_track_artist_in_region


def test_build_dedupe_key_is_stable() -> None:
    key_one = build_dedupe_key(
        artist_name="Fred again..",
        venue="The Forum",
        city="Inglewood",
        event_datetime=datetime(2026, 5, 1, 20, 0),
    )
    key_two = build_dedupe_key(
        artist_name="fred again..",
        venue="the forum",
        city="inglewood",
        event_datetime=datetime(2026, 5, 1, 20, 0),
    )
    assert key_one == key_two


def test_infer_presale_type_detects_credit_card() -> None:
    assert infer_presale_type("Citi cardmember presale starts tomorrow") == PresaleType.CARD


def test_geo_filter_allows_us_wide_tier_1() -> None:
    artist = Artist(name="Test Artist", tier=ArtistTier.TIER1, travel_scope=TravelScope.US_WIDE)
    assert should_track_artist_in_region(artist, "NV", "US") is True
