from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import DiscoveryTaskStatus, ProviderName


class DiscoveryTask(Base):
    __tablename__ = "discovery_tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    artist_id: Mapped[int] = mapped_column(ForeignKey("artists.id"), index=True)
    provider: Mapped[ProviderName] = mapped_column(Enum(ProviderName), index=True)
    status: Mapped[DiscoveryTaskStatus] = mapped_column(Enum(DiscoveryTaskStatus), default=DiscoveryTaskStatus.PENDING, index=True)
    reason: Mapped[str] = mapped_column(String(255))
    run_after: Mapped[datetime] = mapped_column(DateTime, index=True)
    attempt_count: Mapped[int] = mapped_column(default=0)
    last_error: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    context: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
