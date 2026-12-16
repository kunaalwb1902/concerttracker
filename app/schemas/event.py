from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import PresaleType, ProviderName
from app.schemas.price_snapshot import EventMarketplaceLinkResponse, EventPriceSourceResponse


class EventResponse(BaseModel):
    id: int
    artist_name: str
    title: str
    provider: ProviderName
    city: str
    region: Optional[str]
    country: Optional[str]
    venue: str
    travel_scope: Optional[str] = None
    event_datetime: datetime
    presale_datetime: Optional[datetime]
    general_sale_datetime: Optional[datetime]
    presale_type: PresaleType
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    price_currency: Optional[str] = None
    price_fees_known: bool = False
    price_last_updated: Optional[datetime] = None
    best_price_source: Optional[str] = None
    best_min_price: Optional[float] = None
    best_max_price: Optional[float] = None
    latest_prices: list[EventPriceSourceResponse] = Field(default_factory=list)
    marketplace_links: list[EventMarketplaceLinkResponse] = Field(default_factory=list)
    ticket_url: str
    is_festival: bool
    is_hidden: bool
    is_favorite: bool

    model_config = ConfigDict(from_attributes=True)
