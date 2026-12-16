from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.enums import ChannelType, ReminderType


class ReminderJob(Base):
    __tablename__ = "reminder_jobs"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[Optional[int]] = mapped_column(ForeignKey("events.id"), nullable=True, index=True)
    reminder_type: Mapped[ReminderType] = mapped_column(Enum(ReminderType), index=True)
    channel: Mapped[ChannelType] = mapped_column(Enum(ChannelType), index=True)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime, index=True)
    sent_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    is_cancelled: Mapped[bool] = mapped_column(Boolean, default=False)

    event = relationship("Event", back_populates="reminders")
