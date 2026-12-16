from __future__ import annotations

import logging
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import Settings
from app.clients.ticketmaster import TicketmasterClient
from app.models.artist import Artist
from app.models.enums import PresaleType, ProviderName
from app.repositories.artist_repository import ArtistRepository
from app.repositories.discovery_task_repository import DiscoveryTaskRepository
from app.services.types import DiscoveredEvent, DiscoveryFollowUp, DiscoveryRunResult
from app.services.utils import build_dedupe_key, looks_like_festival, parse_datetime, should_track_artist_in_region


logger = logging.getLogger(__name__)


class ConcertDiscoveryAgent:
    def __init__(self, db: Session, settings: Settings) -> None:
        self.db = db
        self.settings = settings
        self.artist_repository = ArtistRepository(db)
        self.discovery_task_repository = DiscoveryTaskRepository(db)
        self.ticketmaster = TicketmasterClient(settings)

    def discover(self) -> DiscoveryRunResult:
        result = DiscoveryRunResult()
        for artist in self.artist_repository.list_active():
            artist_result = self._discover_for_artist(artist)
            result.events.extend(artist_result.events)
            result.follow_ups.extend(artist_result.follow_ups)
        return result

    def _discover_for_artist(self, artist: Artist) -> DiscoveryRunResult:
        result = DiscoveryRunResult()
        try:
            records = self.ticketmaster.search_artist_events(artist.name)
        except Exception as exc:  # noqa: BLE001
            logger.warning("Discovery failed for %s via %s: %s", artist.name, ProviderName.TICKETMASTER.value, exc)
            result.follow_ups.append(
                DiscoveryFollowUp(
                    artist_id=artist.id,
                    provider=ProviderName.TICKETMASTER,
                    reason="source_request_failed",
                    run_after=datetime.utcnow() + timedelta(hours=2),
                    context={"artist_name": artist.name, "error": str(exc)},
                )
            )
            return result
        for record in records:
            normalized, reason = self._evaluate_ticketmaster_record(artist, record)
            if normalized:
                result.events.append(normalized)
                if self._is_incomplete_event(normalized):
                    result.follow_ups.append(
                        DiscoveryFollowUp(
                            artist_id=artist.id,
                            provider=ProviderName.TICKETMASTER,
                            reason="event_missing_details",
                            run_after=datetime.utcnow() + timedelta(hours=6),
                            context={
                                "artist_name": artist.name,
                                "provider_event_id": normalized.provider_event_id,
                                "title": normalized.title,
                            },
                        )
                    )
        return result

    def debug_artist(self, artist_id: int) -> dict:
        artist = self.artist_repository.get_by_id(artist_id)
        if not artist:
            return {"error": "Artist not found."}

        pending_tasks = self.discovery_task_repository.list_pending_for_artist(artist_id)
        try:
            resolution = self.ticketmaster.resolve_artist_events(artist.name)
        except Exception as exc:  # noqa: BLE001
            return {
                "artist": {
                    "id": artist.id,
                    "name": artist.name,
                    "tier": artist.tier.value,
                    "travel_scope": artist.travel_scope.value,
                },
                "provider": ProviderName.TICKETMASTER.value,
                "error": str(exc),
                "pending_follow_ups": [
                    {
                        "reason": task.reason,
                        "run_after": task.run_after.isoformat(),
                        "attempt_count": task.attempt_count,
                    }
                    for task in pending_tasks
                ],
            }

        records = resolution["events"]
        accepted: list[dict] = []
        filtered: list[dict] = []
        reason_counts: dict[str, int] = {}

        for record in records:
            normalized, reason = self._evaluate_ticketmaster_record(artist, record)
            if normalized:
                accepted.append(
                    {
                        "title": normalized.title,
                        "city": normalized.city,
                        "region": normalized.region,
                        "venue": normalized.venue,
                        "event_datetime": normalized.event_datetime.isoformat(),
                        "ticket_url": normalized.ticket_url,
                        "is_incomplete": self._is_incomplete_event(normalized),
                    }
                )
            else:
                reason_counts[reason] = reason_counts.get(reason, 0) + 1
                filtered.append(
                    {
                        "title": record.get("name", artist.name),
                        "reason": reason,
                    }
                )

        matched_attraction = resolution.get("matched_attraction")
        attraction_summary = None
        if matched_attraction:
            attraction_summary = {
                "id": matched_attraction.get("id"),
                "name": matched_attraction.get("name"),
                "score": matched_attraction.get("_debug_score"),
                "upcoming_events": (matched_attraction.get("upcomingEvents") or {}).get("_total"),
            }

        return {
            "artist": {
                "id": artist.id,
                "name": artist.name,
                "tier": artist.tier.value,
                "travel_scope": artist.travel_scope.value,
                "exclude_festivals": artist.exclude_festivals,
            },
            "provider": ProviderName.TICKETMASTER.value,
            "matched_attraction": attraction_summary,
            "attraction_candidates": [
                {
                    "id": attraction.get("id"),
                    "name": attraction.get("name"),
                    "upcoming_events": (attraction.get("upcomingEvents") or {}).get("_total"),
                }
                for attraction in resolution.get("attractions", [])[:5]
            ],
            "raw_event_count": len(records),
            "accepted_event_count": len(accepted),
            "filtered_event_count": len(filtered),
            "filtered_reason_counts": reason_counts,
            "accepted_events": accepted[:8],
            "filtered_examples": filtered[:8],
            "pending_follow_ups": [
                {
                    "reason": task.reason,
                    "run_after": task.run_after.isoformat(),
                    "attempt_count": task.attempt_count,
                }
                for task in pending_tasks
            ],
        }

    @staticmethod
    def _is_incomplete_event(event: DiscoveredEvent) -> bool:
        missing_location = event.city == "Unknown" or event.venue == "Unknown venue"
        missing_ticket = not bool(event.ticket_url)
        return missing_location or missing_ticket

    def _normalize_ticketmaster_record(self, artist: Artist, record: dict) -> DiscoveredEvent | None:
        normalized, _ = self._evaluate_ticketmaster_record(artist, record)
        return normalized

    def _evaluate_ticketmaster_record(self, artist: Artist, record: dict) -> tuple[DiscoveredEvent | None, str]:
        venue = ((record.get("_embedded") or {}).get("venues") or [{}])[0]
        presales = (record.get("sales") or {}).get("presales") or []
        public_sale = ((record.get("sales") or {}).get("public") or {})
        price_ranges = record.get("priceRanges") or []
        event_datetime = parse_datetime(((record.get("dates") or {}).get("start") or {}).get("dateTime"))
        presale = parse_datetime(presales[0].get("startDateTime")) if presales else None
        general_sale = parse_datetime(public_sale.get("startDateTime"))
        city = (venue.get("city") or {}).get("name")
        region = (venue.get("state") or {}).get("stateCode")
        country = (venue.get("country") or {}).get("countryCode")
        title = record.get("name", artist.name)
        ticket_url = record.get("url") or ""
        provider_event_id = record.get("id")
        min_price = price_ranges[0].get("min") if price_ranges else None
        max_price = price_ranges[0].get("max") if price_ranges else None
        price_currency = price_ranges[0].get("currency") if price_ranges else None
        if not event_datetime:
            return None, "missing_event_datetime"
        venue_name = venue.get("name", "Unknown venue")
        is_festival = looks_like_festival(title, venue_name)
        if artist.exclude_festivals and is_festival:
            return None, "filtered_festival"
        if not should_track_artist_in_region(artist, city, region, country):
            return None, "filtered_geography"

        return DiscoveredEvent(
            artist_id=artist.id,
            artist_name=artist.name,
            title=title,
            provider=ProviderName.TICKETMASTER,
            provider_event_id=provider_event_id,
            dedupe_key=build_dedupe_key(
                artist_name=artist.name,
                venue=venue_name,
                city=city or "unknown-city",
                event_datetime=event_datetime,
            ),
            city=city or "Unknown",
            region=region,
            country=country,
            venue=venue_name,
            event_datetime=event_datetime,
            presale_datetime=presale,
            general_sale_datetime=general_sale,
            presale_type=PresaleType.UNKNOWN if not presales else PresaleType.ARTIST,
            min_price=min_price,
            max_price=max_price,
            price_currency=price_currency,
            price_fees_known=True if price_ranges else False,
            ticket_url=ticket_url,
            is_festival=is_festival,
            raw_payload=record,
        ), "accepted"
