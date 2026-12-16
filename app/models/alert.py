from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.enums import ChannelType, ReminderType


class AlertHistory(Base):
    __tablename__ = "alert_history"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_id: Mapped[Optional[int]] = mapped_column(ForeignKey("events.id"), nullable=True, index=True)
    reminder_type: Mapped[ReminderType] = mapped_column(Enum(ReminderType), index=True)
    channel: Mapped[ChannelType] = mapped_column(Enum(ChannelType), index=True)
    recipient: Mapped[str] = mapped_column(String(255))
    sent_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    delivery_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
