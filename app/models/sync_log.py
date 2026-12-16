from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class SyncLog(Base):
    __tablename__ = "sync_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    started_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    finished_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    imported_artists: Mapped[int] = mapped_column(Integer, default=0)
    artists_processed: Mapped[int] = mapped_column(Integer, default=0)
    discovered_events: Mapped[int] = mapped_column(Integer, default=0)
    scheduled_reminders: Mapped[int] = mapped_column(Integer, default=0)
    queued_follow_ups: Mapped[int] = mapped_column(Integer, default=0)
    due_follow_ups: Mapped[int] = mapped_column(Integer, default=0)
    digest_events: Mapped[int] = mapped_column(Integer, default=0)
    error_count: Mapped[int] = mapped_column(Integer, default=0)
    status: Mapped[str] = mapped_column(String(32), default="completed")
    error_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
