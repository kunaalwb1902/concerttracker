from __future__ import annotations

from datetime import datetime, timezone
import unicodedata

import httpx
from sqlalchemy.orm import Session

from app.clients.spotify import SpotifyClient
from app.core.config import Settings
from app.models.enums import ArtistSource, ArtistTier, TravelScope
from app.repositories.artist_repository import ArtistRepository
from app.repositories.token_repository import TokenRepository


class ArtistIngestionAgent:
    def __init__(self, db: Session, settings: Settings, spotify_client: SpotifyClient | None = None) -> None:
        self.db = db
        self.settings = settings
        self.spotify_client = spotify_client or SpotifyClient(settings)
        self.artist_repository = ArtistRepository(db)
        self.token_repository = TokenRepository(db)

    def ingest_spotify_sources(self) -> int:
        token = self.token_repository.get("spotify")
        if not token:
            return 0
        token = self._refresh_if_needed(token)

        imported = 0
        limit = self.settings.spotify_import_limit
        try:
            followed = self.spotify_client.fetch_followed_artists(token.access_token, limit=limit)
            top = self.spotify_client.fetch_top_artists(token.access_token, limit=limit)
            recent = self.spotify_client.fetch_recent_artists(token.access_token, limit=limit)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code != 401 or not token.refresh_token:
                return 0
            token = self._force_refresh(token.refresh_token, token.refresh_token)
            try:
                followed = self.spotify_client.fetch_followed_artists(token.access_token, limit=limit)
                top = self.spotify_client.fetch_top_artists(token.access_token, limit=limit)
                recent = self.spotify_client.fetch_recent_artists(token.access_token, limit=limit)
            except httpx.HTTPStatusError:
                return 0

        imported += self._persist_spotify_artists(followed, ArtistTier.TIER2, ArtistSource.SPOTIFY_FOLLOWED)
        imported += self._persist_spotify_artists(top, ArtistTier.TIER2, ArtistSource.SPOTIFY_TOP)
        imported += self._persist_spotify_artists(recent, ArtistTier.TIER3, ArtistSource.SPOTIFY_RECENT)
        self.db.commit()
        return imported

    def _refresh_if_needed(self, token):
        if token.expires_at and token.expires_at.timestamp() <= datetime.now(timezone.utc).timestamp():
            if not token.refresh_token:
                return token
            return self._force_refresh(token.refresh_token, token.refresh_token)
        return token

    def _force_refresh(self, refresh_token: str, fallback_refresh_token: str):
        refreshed = self.spotify_client.refresh_token(refresh_token)
        token = self.token_repository.save(
            provider="spotify",
            access_token=refreshed["access_token"],
            refresh_token=refreshed.get("refresh_token", fallback_refresh_token),
            token_type=refreshed.get("token_type"),
            scope=refreshed.get("scope"),
            expires_at=refreshed.get("expires_at"),
        )
        self.db.commit()
        return token

    def add_manual_artist(
        self,
        *,
        name: str,
        spotify_id: str | None,
        tier: ArtistTier,
        travel_scope: TravelScope,
        exclude_festivals: bool,
        official_site_url: str | None,
        image_url: str | None = None,
    ):
        artist = self.artist_repository.upsert_artist(
            name=name,
            tier=tier,
            source_name=ArtistSource.MANUAL,
            spotify_id=spotify_id,
            travel_scope=travel_scope,
            exclude_festivals=exclude_festivals,
            official_site_url=official_site_url,
            image_url=image_url,
        )
        self.db.commit()
        self.db.refresh(artist)
        return artist

    def suggest_artists(self, query: str, limit: int = 5) -> list[dict]:
        normalized_query = query.strip()
        if len(normalized_query) < 2:
            return []

        local_matches = self._local_suggestions(normalized_query, limit=limit)
        token = self.token_repository.get("spotify")
        if not token:
            return local_matches

        try:
            token = self._refresh_if_needed(token)
        except httpx.HTTPError:
            # A revoked/expired Spotify token should not break autocomplete.
            # The caller can still use local matches and reconnect Spotify.
            return local_matches
        spotify_items: list[dict] = []
        try:
            spotify_items = self.spotify_client.search_artists(token.access_token, normalized_query, limit=limit)
        except httpx.HTTPStatusError as exc:
            if exc.response.status_code == 401 and token.refresh_token:
                token = self._force_refresh(token.refresh_token, token.refresh_token)
                try:
                    spotify_items = self.spotify_client.search_artists(token.access_token, normalized_query, limit=limit)
                except httpx.HTTPStatusError:
                    spotify_items = []

        query_key = self._artist_key(normalized_query)
        spotify_items.sort(
            key=lambda item: (
                self._artist_key(str(item.get("name", ""))) != query_key,
                not self._artist_key(str(item.get("name", ""))).startswith(query_key),
                len(str(item.get("name", ""))),
            )
        )

        suggestions: list[dict] = []
        seen_ids: set[str] = set()
        seen_names: set[str] = set()

        for item in local_matches:
            seen_ids.add(item["spotify_id"] or "")
            seen_names.add(item["name"].lower())
            suggestions.append(item)

        for item in spotify_items:
            spotify_id = item.get("id")
            name = item.get("name", "").strip()
            if not name:
                continue
            if spotify_id and spotify_id in seen_ids:
                continue
            if name.lower() in seen_names:
                continue
            seen_ids.add(spotify_id or "")
            seen_names.add(name.lower())
            suggestions.append(
                {
                    "name": name,
                    "spotify_id": spotify_id,
                    "source": "spotify_search",
                    "image_url": ((item.get("images") or [{}])[0] or {}).get("url"),
                    "subtitle": f"{item.get('followers', {}).get('total', 0):,} followers" if item.get("followers") else "",
                }
            )
            if len(suggestions) >= limit:
                break

        return suggestions[:limit]

    def _local_suggestions(self, query: str, limit: int = 5) -> list[dict]:
        lowered = query.lower()
        matches = []
        for artist in self.artist_repository.list_all():
            if lowered in artist.name.lower():
                matches.append(
                    {
                        "name": artist.name,
                        "spotify_id": artist.spotify_id,
                        "source": "tracked",
                        "image_url": artist.image_url,
                        "subtitle": "Already tracked",
                    }
                )
            if len(matches) >= limit:
                break
        return matches

    @staticmethod
    def _artist_key(value: str) -> str:
        normalized = unicodedata.normalize("NFKD", value)
        without_marks = "".join(char for char in normalized if not unicodedata.combining(char))
        return " ".join(without_marks.casefold().split())

    def _persist_spotify_artists(self, artists: list[dict], tier: ArtistTier, source_name: ArtistSource) -> int:
        count = 0
        for index, item in enumerate(artists, start=1):
            self.artist_repository.upsert_artist(
                name=item["name"],
                spotify_id=item.get("id"),
                tier=tier,
                source_name=source_name,
                source_rank=index,
                travel_scope=TravelScope.US_WIDE if tier == ArtistTier.TIER1 and self.settings.tier1_us_wide_default else TravelScope.CALIFORNIA,
                exclude_festivals=self.settings.default_exclude_festivals,
                official_site_url=(item.get("external_urls") or {}).get("spotify"),
                image_url=((item.get("images") or [{}])[0] or {}).get("url"),
                raw_payload=str(item),
            )
            count += 1
        return count
