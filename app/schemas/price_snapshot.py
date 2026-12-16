from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class PriceSnapshotResponse(BaseModel):
    id: int
    event_id: int
    source: str
    min_price: Optional[float]
    max_price: Optional[float]
    currency: Optional[str]
    fees_known: bool
    listing_url: Optional[str]
    captured_at: datetime

    model_config = ConfigDict(from_attributes=True)


class EventPriceSourceResponse(BaseModel):
    source: str
    min_price: Optional[float]
    max_price: Optional[float]
    currency: Optional[str]
    fees_known: bool
    listing_url: Optional[str]
    captured_at: datetime


class EventMarketplaceLinkResponse(BaseModel):
    source: str
    url: str
    label: str
