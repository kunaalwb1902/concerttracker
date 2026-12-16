from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.pulse_item import PulseItem
from app.repositories.pulse_repository import PulseRepository


router = APIRouter()


@router.get("")
def list_pulse_items(db: Session = Depends(get_db)) -> list[dict]:
    return [
        {
            "id": item.id,
            "kind": item.kind,
            "title": item.title,
            "reason": item.reason,
            "priority": item.priority,
            "artist_id": item.artist_id,
            "event_id": item.event_id,
            "action_url": item.action_url,
            "created_at": item.created_at.isoformat(),
            "seen_at": item.seen_at.isoformat() if item.seen_at else None,
        }
        for item in PulseRepository(db).list_active()
    ]


@router.patch("/{item_id}")
def update_pulse_item(item_id: int, action: dict, db: Session = Depends(get_db)) -> dict:
    item = db.get(PulseItem, item_id)
    if not item:
        raise HTTPException(status_code=404, detail="Pulse item not found.")
    repository = PulseRepository(db)
    if action.get("action") == "seen":
        repository.mark_seen(item)
    elif action.get("action") == "dismiss":
        repository.dismiss(item)
    else:
        raise HTTPException(status_code=400, detail="Action must be 'seen' or 'dismiss'.")
    db.commit()
    return {"status": "updated"}
