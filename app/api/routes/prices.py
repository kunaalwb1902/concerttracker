from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.clients.seatgeek import SeatGeekClient
from app.core.config import get_settings
from app.db.session import get_db
from app.services.price_scrape_demo import extract_visible_lowest_price
from app.services.price_service import PriceService


router = APIRouter()


class PriceExtractionDemoRequest(BaseModel):
    html: str


@router.get("/seatgeek/status")
def seatgeek_status() -> dict[str, Any]:
    settings = get_settings()
    return {
        "configured": SeatGeekClient(settings).is_configured(),
        "client_id_present": bool(settings.seatgeek_client_id),
        "client_secret_present": bool(settings.seatgeek_client_secret),
    }


@router.post("/seatgeek/refresh")
def refresh_seatgeek_prices(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
) -> dict:
    return PriceService(db, get_settings()).refresh_seatgeek_prices(limit=limit).as_dict()


@router.post("/demo/extract")
def extract_price_demo(payload: PriceExtractionDemoRequest) -> dict[str, Any]:
    result = extract_visible_lowest_price(payload.html)
    return {
        "min_price": result.min_price,
        "currency": result.currency,
        "confidence": result.confidence,
        "source_text": result.source_text,
        "reason": result.reason,
    }
