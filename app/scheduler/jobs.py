from __future__ import annotations

from datetime import datetime

from app.core.config import get_settings
from app.db.session import SessionLocal
from app.services.digest_service import DigestService
from app.services.sync_service import SyncService
from app.agents.notification_agent import NotificationAgent


def run_sync_job() -> dict[str, int]:
    settings = get_settings()
    db = SessionLocal()
    try:
        return SyncService(db, settings).run_full_sync()
    finally:
        db.close()


def run_reminder_job() -> dict[str, int]:
    settings = get_settings()
    db = SessionLocal()
    try:
        digest_html, digest_events = DigestService(db).build_daily_digest(datetime.utcnow())
        sent = NotificationAgent(db, settings).process_due_reminders(datetime.utcnow(), digest_html=digest_html)
        return {"sent": sent, "digest_events": digest_events}
    finally:
        db.close()
