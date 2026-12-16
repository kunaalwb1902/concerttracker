from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.base import Base
from app.models.artist import Artist
from app.models.enums import ChannelType, PresaleType, ProviderName, ReminderType
from app.repositories.event_repository import EventRepository
from app.repositories.reminder_repository import ReminderRepository
from app.services.types import DiscoveredEvent


def test_event_repository_deduplicates_by_key() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, expire_on_commit=False)()
    artist = Artist(name="The National")
    session.add(artist)
    session.flush()
    repo = EventRepository(session)
    payload = DiscoveredEvent(
        artist_id=artist.id,
        artist_name=artist.name,
        title="The National Live",
        provider=ProviderName.TICKETMASTER,
        provider_event_id="abc",
        dedupe_key="same-key",
        city="Los Angeles",
        region="CA",
        country="US",
        venue="Hollywood Bowl",
        event_datetime=datetime(2026, 7, 1, 20, 0),
        presale_datetime=None,
        general_sale_datetime=None,
        presale_type=PresaleType.UNKNOWN,
        ticket_url="https://example.com",
        is_festival=False,
        raw_payload={},
    )
    _, created_first = repo.upsert_event(payload)
    _, created_second = repo.upsert_event(payload)
    assert created_first is True
    assert created_second is False


def test_reminder_repository_ensures_unique_jobs() -> None:
    engine = create_engine("sqlite:///:memory:", future=True)
    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, expire_on_commit=False)()
    repo = ReminderRepository(session)
    scheduled_for = datetime(2026, 6, 1, 10, 0)
    assert repo.ensure_job(event_id=1, reminder_type=ReminderType.NEW_EVENT, channel=ChannelType.EMAIL, scheduled_for=scheduled_for) is True
    assert repo.ensure_job(event_id=1, reminder_type=ReminderType.NEW_EVENT, channel=ChannelType.EMAIL, scheduled_for=scheduled_for) is False
    assert len(repo.due_jobs(datetime(2026, 6, 1, 10, 1))) == 1
