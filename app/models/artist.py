from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ArtistTier, TravelScope


class Artist(Base):
    __tablename__ = "artists"

    id: Mapped[int] = mapped_column(primary_key=True)
    spotify_id: Mapped[Optional[str]] = mapped_column(String(128), unique=True, nullable=True)
    name: Mapped[str] = mapped_column(String(255), index=True)
    tier: Mapped[ArtistTier] = mapped_column(Enum(ArtistTier), default=ArtistTier.TIER3, index=True)
    travel_scope: Mapped[TravelScope] = mapped_column(Enum(TravelScope), default=TravelScope.CALIFORNIA)
    exclude_festivals: Mapped[bool] = mapped_column(Boolean, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    priority_score: Mapped[int] = mapped_column(Integer, default=0)
    official_site_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    first_observed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    last_observed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    last_observed_source: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    sources = relationship("ArtistSourceRecord", back_populates="artist", cascade="all, delete-orphan")
    events = relationship("Event", back_populates="artist", cascade="all, delete-orphan")


class ArtistSourceRecord(Base):
    __tablename__ = "artist_sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id"), index=True)
    source_name: Mapped[str] = mapped_column(String(64), index=True)
    source_rank: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    raw_payload: Mapped[Optional[str]] = mapped_column(String, nullable=True)
    last_observed_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    artist = relationship("Artist", back_populates="sources")
