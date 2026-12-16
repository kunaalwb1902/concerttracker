from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import PresaleType, ProviderName


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id"), index=True)
    provider: Mapped[ProviderName] = mapped_column(Enum(ProviderName), index=True)
    provider_event_id: Mapped[Optional[str]] = mapped_column(String(128), nullable=True)
    dedupe_key: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    artist_name: Mapped[str] = mapped_column(String(255))
    title: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(255), index=True)
    region: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    venue: Mapped[str] = mapped_column(String(255))
    event_datetime: Mapped[datetime] = mapped_column(DateTime, index=True)
    presale_datetime: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    general_sale_datetime: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    presale_type: Mapped[PresaleType] = mapped_column(Enum(PresaleType), default=PresaleType.UNKNOWN)
    ticket_url: Mapped[str] = mapped_column(String(500))
    is_festival: Mapped[bool] = mapped_column(Boolean, default=False)
    is_hidden: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    min_price: Mapped[Optional[float]] = mapped_column(nullable=True)
    max_price: Mapped[Optional[float]] = mapped_column(nullable=True)
    price_currency: Mapped[Optional[str]] = mapped_column(String(16), nullable=True)
    price_fees_known: Mapped[bool] = mapped_column(Boolean, default=False)
    price_last_updated: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    announcement_detected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_observed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    raw_payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    artist = relationship("Artist", back_populates="events")
    presales = relationship("PresaleMetadata", back_populates="event", cascade="all, delete-orphan")
    reminders = relationship("ReminderJob", back_populates="event", cascade="all, delete-orphan")


class PresaleMetadata(Base):
    __tablename__ = "presale_metadata"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[int] = mapped_column(ForeignKey("events.id"), index=True)
    sale_type: Mapped[PresaleType] = mapped_column(Enum(PresaleType), default=PresaleType.UNKNOWN)
    starts_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    ends_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    access_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    confidence: Mapped[str] = mapped_column(String(32), default="medium")
    source_reference: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    event = relationship("Event", back_populates="presales")
