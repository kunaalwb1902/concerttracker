from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.artist import Artist, ArtistSourceRecord
from app.models.enums import ArtistSource, ArtistTier, TravelScope


class ArtistRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_active(self) -> list[Artist]:
        return list(self.db.scalars(select(Artist).where(Artist.is_active.is_(True)).order_by(Artist.priority_score.desc())))

    def list_all(self) -> list[Artist]:
        return list(self.db.scalars(select(Artist).order_by(Artist.priority_score.desc(), Artist.name.asc())))

    def find_by_spotify_id(self, spotify_id: str) -> Artist | None:
        return self.db.scalar(select(Artist).where(Artist.spotify_id == spotify_id))

    def find_by_name(self, name: str) -> Artist | None:
        return self.db.scalar(select(Artist).where(Artist.name == name))

    def get_by_id(self, artist_id: int) -> Artist | None:
        return self.db.scalar(select(Artist).where(Artist.id == artist_id))

    def upsert_artist(
        self,
        *,
        name: str,
        tier: ArtistTier,
        source_name: ArtistSource,
        spotify_id: str | None = None,
        source_rank: int | None = None,
        travel_scope: TravelScope = TravelScope.CALIFORNIA,
        exclude_festivals: bool = False,
        official_site_url: str | None = None,
        image_url: str | None = None,
        raw_payload: str | None = None,
    ) -> Artist:
        observed_at = datetime.utcnow()
        artist = self.find_by_spotify_id(spotify_id) if spotify_id else self.find_by_name(name)
        if not artist:
            artist = Artist(
                name=name,
                spotify_id=spotify_id,
                tier=tier,
                travel_scope=travel_scope,
                exclude_festivals=exclude_festivals,
                official_site_url=official_site_url,
                image_url=image_url,
                priority_score=self._priority_score(tier, source_rank),
                first_observed_at=observed_at,
                last_observed_at=observed_at,
                last_observed_source=source_name.value,
            )
            self.db.add(artist)
            self.db.flush()
        else:
            artist.tier = self._highest_tier(artist.tier, tier)
            artist.priority_score = max(artist.priority_score, self._priority_score(tier, source_rank))
            artist.travel_scope = travel_scope if artist.tier == ArtistTier.TIER1 else artist.travel_scope
            artist.exclude_festivals = artist.exclude_festivals or exclude_festivals
            artist.official_site_url = official_site_url or artist.official_site_url
            artist.image_url = image_url or artist.image_url
            artist.last_observed_at = observed_at
            artist.last_observed_source = source_name.value

        existing_source = self.db.scalar(
            select(ArtistSourceRecord).where(
                ArtistSourceRecord.artist_id == artist.id,
                ArtistSourceRecord.source_name == source_name.value,
            )
        )
        if not existing_source:
            self.db.add(
                ArtistSourceRecord(
                    artist_id=artist.id,
                    source_name=source_name.value,
                    source_rank=source_rank,
                    raw_payload=raw_payload,
                    last_observed_at=observed_at,
                )
            )
        else:
            existing_source.last_observed_at = observed_at
            existing_source.source_rank = source_rank
            existing_source.raw_payload = raw_payload or existing_source.raw_payload
        return artist

    def update_artist(
        self,
        artist: Artist,
        *,
        name: str | None = None,
        tier: ArtistTier | None = None,
        travel_scope: TravelScope | None = None,
        exclude_festivals: bool | None = None,
        official_site_url: str | None = None,
        image_url: str | None = None,
        is_active: bool | None = None,
    ) -> Artist:
        if name is not None:
            artist.name = name
        if tier is not None:
            artist.tier = tier
            artist.priority_score = max(artist.priority_score, self._priority_score(tier, None))
        if travel_scope is not None:
            artist.travel_scope = travel_scope
        if exclude_festivals is not None:
            artist.exclude_festivals = exclude_festivals
        if official_site_url is not None:
            artist.official_site_url = official_site_url
        if image_url is not None:
            artist.image_url = image_url
        if is_active is not None:
            artist.is_active = is_active
        return artist

    def delete_artist(self, artist: Artist) -> None:
        self.db.delete(artist)

    @staticmethod
    def _highest_tier(left: ArtistTier, right: ArtistTier) -> ArtistTier:
        ranking = {
            ArtistTier.TIER1: 3,
            ArtistTier.TIER2: 2,
            ArtistTier.TIER3: 1,
        }
        return left if ranking[left] >= ranking[right] else right

    @staticmethod
    def _priority_score(tier: ArtistTier, source_rank: int | None) -> int:
        base = {
            ArtistTier.TIER1: 10_000,
            ArtistTier.TIER2: 5_000,
            ArtistTier.TIER3: 1_000,
        }[tier]
        if source_rank is None:
            return base
        return base + max(0, 1_000 - source_rank)
