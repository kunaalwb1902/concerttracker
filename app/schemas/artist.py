from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, HttpUrl

from app.models.enums import ArtistTier, TravelScope


class ManualArtistCreate(BaseModel):
    name: str
    spotify_id: Optional[str] = None
    official_site_url: Optional[HttpUrl] = None
    image_url: Optional[HttpUrl] = None
    tier: ArtistTier = ArtistTier.TIER1
    travel_scope: TravelScope = TravelScope.US_WIDE
    exclude_festivals: bool = False


class ArtistUpdate(BaseModel):
    name: Optional[str] = None
    tier: Optional[ArtistTier] = None
    travel_scope: Optional[TravelScope] = None
    exclude_festivals: Optional[bool] = None
    official_site_url: Optional[HttpUrl] = None
    image_url: Optional[HttpUrl] = None
    is_active: Optional[bool] = None


class ArtistResponse(BaseModel):
    id: int
    name: str
    tier: ArtistTier
    travel_scope: TravelScope
    exclude_festivals: bool
    priority_score: int
    official_site_url: Optional[str]
    image_url: Optional[str]
    is_active: bool
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
