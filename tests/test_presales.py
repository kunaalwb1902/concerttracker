from datetime import datetime

from app.agents.presale_detection_agent import PresaleDetectionAgent
from app.models.event import Event
from app.models.enums import PresaleType, ProviderName


def test_presale_detection_agent_keeps_explicit_presale_and_general_sale() -> None:
    event = Event(
        artist_id=1,
        provider=ProviderName.TICKETMASTER,
        dedupe_key="abc",
        artist_name="MUNA",
        title="Artist presale opens now",
        city="Los Angeles",
        venue="Greek Theatre",
        event_datetime=datetime(2026, 8, 1, 20, 0),
        presale_datetime=datetime(2026, 5, 1, 10, 0),
        general_sale_datetime=datetime(2026, 5, 3, 10, 0),
        presale_type=PresaleType.ARTIST,
        ticket_url="https://example.com",
        raw_payload={},
    )
    windows = PresaleDetectionAgent().detect(event)
    assert len(windows) == 2
    assert windows[0].sale_type == PresaleType.ARTIST
