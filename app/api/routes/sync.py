from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.agents.notification_agent import NotificationAgent
from app.core.config import get_settings
from app.db.session import get_db
from app.repositories.sync_log_repository import SyncLogRepository
from app.schemas.sync import SyncResponse
from app.schemas.sync_log import SyncLogResponse
from app.services.digest_service import DigestService
from app.services.sync_service import SyncService


router = APIRouter()


@router.post("/full", response_model=SyncResponse)
def run_full_sync(db: Session = Depends(get_db)) -> SyncResponse:
    result = SyncService(db, get_settings()).run_full_sync()
    return SyncResponse(**result)


@router.post("/reminders/process")
def process_reminders(db: Session = Depends(get_db)) -> dict[str, int]:
    digest_html, digest_events = DigestService(db).build_daily_digest(datetime.utcnow())
    sent = NotificationAgent(db, get_settings()).process_due_reminders(datetime.utcnow(), digest_html=digest_html)
    return {"sent": sent, "digest_events": digest_events}


@router.get("/history", response_model=list[SyncLogResponse])
def sync_history(db: Session = Depends(get_db)) -> list[SyncLogResponse]:
    return SyncLogRepository(db).list_recent()
