from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.clients.spotify import SpotifyClient
from app.core.config import get_settings
from app.db.session import get_db
from app.repositories.token_repository import TokenRepository


router = APIRouter()


@router.get("/spotify/connect")
def spotify_connect() -> dict[str, str]:
    settings = get_settings()
    client = SpotifyClient(settings)
    return {"authorize_url": client.build_authorize_url()}


@router.get("/spotify/status")
def spotify_status(db: Session = Depends(get_db)) -> dict[str, bool]:
    connected = TokenRepository(db).get("spotify") is not None
    return {"connected": connected}


@router.get("/spotify/callback")
def spotify_callback(code: str = Query(...), db: Session = Depends(get_db)) -> dict[str, str]:
    settings = get_settings()
    if not settings.spotify_client_id or not settings.spotify_client_secret:
        raise HTTPException(status_code=400, detail="Spotify credentials are not configured.")
    payload = SpotifyClient(settings).exchange_code(code)
    TokenRepository(db).save(
        provider="spotify",
        access_token=payload["access_token"],
        refresh_token=payload.get("refresh_token"),
        token_type=payload.get("token_type"),
        scope=payload.get("scope"),
        expires_at=payload.get("expires_at"),
    )
    db.commit()
    return RedirectResponse(url="/?spotify=connected", status_code=303)
