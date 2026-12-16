from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

from app.models.enums import PresaleType, ProviderName


@dataclass
class PresaleWindow:
    sale_type: PresaleType
    starts_at: Optional[datetime]
    ends_at: Optional[datetime] = None
    access_notes: Optional[str] = None
    confidence: str = "medium"
    source_reference: Optional[str] = None


@dataclass
class DiscoveredEvent:
    artist_id: int
    artist_name: str
    title: str
    provider: ProviderName
    provider_event_id: Optional[str]
    dedupe_key: str
    city: str
    region: Optional[str]
    country: Optional[str]
    venue: str
    event_datetime: datetime
    presale_datetime: Optional[datetime]
    general_sale_datetime: Optional[datetime]
    presale_type: PresaleType
    ticket_url: str
    is_festival: bool
    min_price: Optional[float] = None
    max_price: Optional[float] = None
    price_currency: Optional[str] = None
    price_fees_known: bool = False
    raw_payload: dict = field(default_factory=dict)


@dataclass
class DiscoveryFollowUp:
    artist_id: int
    provider: ProviderName
    reason: str
    run_after: datetime
    context: dict = field(default_factory=dict)


@dataclass
class DiscoveryRunResult:
    events: list[DiscoveredEvent] = field(default_factory=list)
    follow_ups: list[DiscoveryFollowUp] = field(default_factory=list)
