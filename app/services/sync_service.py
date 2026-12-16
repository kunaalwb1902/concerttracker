from __future__ import annotations

from datetime import datetime, time, timedelta

from sqlalchemy.orm import Session

from app.agents.artist_ingestion_agent import ArtistIngestionAgent
from app.agents.concert_discovery_agent import ConcertDiscoveryAgent
from app.agents.notification_agent import NotificationAgent
from app.core.config import Settings
from app.models.enums import ProviderName
from app.repositories.discovery_task_repository import DiscoveryTaskRepository
from app.repositories.event_repository import EventRepository
from app.repositories.pulse_repository import PulseRepository
from app.repositories.sync_log_repository import SyncLogRepository
from app.services.digest_service import DigestService
from app.services.price_service import PriceService
from app.services.types import DiscoveryRunResult
from app.services.utils import utc_now_naive


class SyncService:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.artist_agent = ArtistIngestionAgent(db, settings)
        self.discovery_agent = ConcertDiscoveryAgent(db, settings)
        self.notification_agent = NotificationAgent(db, settings)
        self.discovery_task_repository = DiscoveryTaskRepository(db)
        self.event_repository = EventRepository(db)
        self.sync_log_repository = SyncLogRepository(db)
        self.digest_service = DigestService(db)
        self.price_service = PriceService(db, settings)
        self.pulse_repository = PulseRepository(db)

    def run_full_sync(self) -> dict[str, int]:
        started_at = utc_now_naive()
        now = started_at
        imported_artists = 0
        discovered_events = 0
        scheduled_reminders = 0
        queued_follow_ups = 0
        price_snapshots_added = 0
        seatgeek_events_checked = 0
        seatgeek_matches_found = 0
        error_count = 0
        error_summary: list[str] = []
        pulse_items_created = 0

        # Provider outages belong in sync history, not in the actionable
        # agent queue. Clear legacy outage tasks from earlier syncs.
        self.discovery_task_repository.dismiss_source_failures()

        existing_artist_ids = {artist.id for artist in self.discovery_agent.artist_repository.list_all()}
        try:
            imported_artists = self.artist_agent.ingest_spotify_sources()
        except Exception as exc:
            error_count += 1
            error_summary.append(f"Spotify import failed ({exc})")

        for artist in self.discovery_agent.artist_repository.list_all():
            if artist.id not in existing_artist_ids and artist.created_at >= started_at:
                _, created = self.pulse_repository.create_unique(
                    fingerprint=f"artist:new:{artist.id}",
                    kind="new_artist",
                    title=f"{artist.name} is on your radar",
                    reason="This artist was newly discovered from your Spotify activity.",
                    priority=3 if artist.tier.value == "tier_1" else 1,
                    artist_id=artist.id,
                )
                pulse_items_created += int(created)

        due_tasks = self.discovery_task_repository.due_tasks(now)
        due_task_count = len(due_tasks)

        try:
            discovery_result = self.discovery_agent.discover()
        except Exception as exc:
            error_count += 1
            error_summary.append(f"Concert discovery failed ({exc})")
            discovery_result = DiscoveryRunResult()
        for follow_up in discovery_result.follow_ups:
            if follow_up.reason == "source_request_failed":
                error_count += 1
                error_text = follow_up.context.get("error", "source request failed")
                error_summary.append(f"{follow_up.context.get('artist_name', 'artist')}: {error_text}")
                continue
            if self.discovery_task_repository.enqueue_unique(
                artist_id=follow_up.artist_id,
                provider=follow_up.provider,
                reason=follow_up.reason,
                run_after=follow_up.run_after,
                context=follow_up.context,
            ):
                queued_follow_ups += 1

        discovered_artist_ids: set[int] = set()
        for discovered in discovery_result.events:
            existing_event = self.event_repository.get_by_dedupe_key(discovered.dedupe_key)
            previous_presale = existing_event.presale_datetime if existing_event else None
            event, created = self.event_repository.upsert_event(discovered)
            discovered_artist_ids.add(discovered.artist_id)
            if discovered.min_price is not None or discovered.max_price is not None:
                self.event_repository.create_price_snapshot(
                    event_id=event.id,
                    source=discovered.provider.value,
                    min_price=discovered.min_price,
                    max_price=discovered.max_price,
                    currency=discovered.price_currency,
                    fees_known=discovered.price_fees_known,
                    listing_url=discovered.ticket_url,
                    captured_at=now,
                )
            self.db.flush()
            if created:
                _, pulse_created = self.pulse_repository.create_unique(
                    fingerprint=f"event:new:{event.id}",
                    kind="new_show",
                    title=f"{event.artist_name} has a new show",
                    reason=f"{event.venue} in {event.city} on {event.event_datetime:%b %-d}.",
                    priority=5 if event.artist_id in existing_artist_ids else 3,
                    artist_id=event.artist_id,
                    event_id=event.id,
                    action_url=event.ticket_url,
                )
                pulse_items_created += int(pulse_created)
                scheduled_reminders += self.notification_agent.schedule_event_notifications(event)
                discovered_events += 1
            elif event.presale_datetime and event.presale_datetime != previous_presale:
                _, pulse_created = self.pulse_repository.create_unique(
                    fingerprint=f"presale:{event.id}:{event.presale_datetime.isoformat()}",
                    kind="presale",
                    title=f"Presale detected for {event.artist_name}",
                    reason=f"Presale opens {event.presale_datetime:%b %-d at %-I:%M %p}.",
                    priority=6,
                    artist_id=event.artist_id,
                    event_id=event.id,
                    action_url=event.ticket_url,
                )
                pulse_items_created += int(pulse_created)

        for artist_id in discovered_artist_ids:
            self.discovery_task_repository.complete_for_artist_provider(
                artist_id=artist_id,
                provider=ProviderName.TICKETMASTER,
            )

        digest_schedule = datetime.combine(now.date(), time(hour=self.settings.daily_digest_hour))
        if digest_schedule <= now:
            digest_schedule += timedelta(days=1)
        self.notification_agent.schedule_daily_digest(digest_schedule)
        self.db.commit()

        seatgeek_result = self.price_service.refresh_seatgeek_prices(limit=50)
        seatgeek_events_checked = seatgeek_result.events_checked
        seatgeek_matches_found = seatgeek_result.matches_found
        price_snapshots_added = seatgeek_result.snapshots_created
        if seatgeek_result.configured and seatgeek_result.errors:
            error_count += len(seatgeek_result.errors)
            error_summary.extend(f"SeatGeek: {message}" for message in seatgeek_result.errors)

        digest_events = 0
        try:
            digest_html, digest_events = self.digest_service.build_daily_digest(now)
            self.notification_agent.process_due_reminders(now, digest_html=digest_html)
        except Exception as exc:
            error_count += 1
            error_summary.append(f"Reminder processing failed ({exc})")
        finished_at = utc_now_naive()
        artists_processed = len(self.discovery_agent.artist_repository.list_active())
        self.sync_log_repository.create(
            started_at=started_at,
            finished_at=finished_at,
            imported_artists=imported_artists,
            artists_processed=artists_processed,
            discovered_events=discovered_events,
            scheduled_reminders=scheduled_reminders,
            queued_follow_ups=queued_follow_ups,
            due_follow_ups=due_task_count,
            digest_events=digest_events,
            error_count=error_count,
            status="completed" if error_count == 0 else "completed_with_errors",
            error_summary=" | ".join(error_summary) if error_summary else None,
        )
        self.db.commit()

        return {
            "imported_artists": imported_artists,
            "artists_processed": artists_processed,
            "discovered_events": discovered_events,
            "scheduled_reminders": scheduled_reminders,
            "digest_events": digest_events,
            "queued_follow_ups": queued_follow_ups,
            "due_follow_ups": due_task_count,
            "price_snapshots_added": price_snapshots_added,
            "seatgeek_events_checked": seatgeek_events_checked,
            "seatgeek_matches_found": seatgeek_matches_found,
            "pulse_items_created": pulse_items_created,
            "error_count": error_count,
            "error_summary": " | ".join(error_summary) if error_summary else None,
        }
