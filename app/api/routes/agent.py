from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.repositories.discovery_task_repository import DiscoveryTaskRepository


router = APIRouter()


@router.get("/follow-ups")
def list_follow_ups(db: Session = Depends(get_db)) -> list[dict]:
    tasks = DiscoveryTaskRepository(db).list_pending()
    return [
        {
            "id": task.id,
            "artist_id": task.artist_id,
            "provider": task.provider.value,
            "reason": task.reason,
            "run_after": task.run_after.isoformat(),
            "attempt_count": task.attempt_count,
            "context": task.context,
        }
        for task in tasks
    ]
