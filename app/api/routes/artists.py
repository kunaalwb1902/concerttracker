from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.agents.artist_ingestion_agent import ArtistIngestionAgent
from app.agents.concert_discovery_agent import ConcertDiscoveryAgent
from app.core.config import get_settings
from app.db.session import get_db
from app.repositories.artist_repository import ArtistRepository
from app.schemas.artist import ArtistResponse, ArtistUpdate, ManualArtistCreate
from app.schemas.suggestion import ArtistSuggestionResponse


router = APIRouter()


@router.get("", response_model=list[ArtistResponse])
def list_artists(db: Session = Depends(get_db)) -> list[ArtistResponse]:
    return ArtistRepository(db).list_all()


@router.get("/suggest", response_model=list[ArtistSuggestionResponse])
def suggest_artists(
    q: str = Query(..., min_length=2),
    limit: int = Query(default=5, ge=1, le=10),
    db: Session = Depends(get_db),
) -> list[ArtistSuggestionResponse]:
    suggestions = ArtistIngestionAgent(db, get_settings()).suggest_artists(q, limit=limit)
    return [ArtistSuggestionResponse(**item) for item in suggestions]


@router.post("/manual", response_model=ArtistResponse)
def add_manual_artist(payload: ManualArtistCreate, db: Session = Depends(get_db)) -> ArtistResponse:
    artist = ArtistIngestionAgent(db, get_settings()).add_manual_artist(
        name=payload.name,
        spotify_id=payload.spotify_id,
        tier=payload.tier,
        travel_scope=payload.travel_scope,
        exclude_festivals=payload.exclude_festivals,
        official_site_url=str(payload.official_site_url) if payload.official_site_url else None,
        image_url=str(payload.image_url) if payload.image_url else None,
    )
    return artist


@router.patch("/{artist_id}", response_model=ArtistResponse)
def update_artist(artist_id: int, payload: ArtistUpdate, db: Session = Depends(get_db)) -> ArtistResponse:
    repository = ArtistRepository(db)
    artist = repository.get_by_id(artist_id)
    if not artist:
        raise HTTPException(status_code=404, detail="Artist not found.")

    repository.update_artist(
        artist,
        name=payload.name,
        tier=payload.tier,
        travel_scope=payload.travel_scope,
        exclude_festivals=payload.exclude_festivals,
        official_site_url=str(payload.official_site_url) if payload.official_site_url else None,
        image_url=str(payload.image_url) if payload.image_url else None,
        is_active=payload.is_active,
    )
    db.commit()
    db.refresh(artist)
    return artist


@router.get("/{artist_id}/debug")
def debug_artist(artist_id: int, db: Session = Depends(get_db)) -> dict:
    return ConcertDiscoveryAgent(db, get_settings()).debug_artist(artist_id)


@router.delete("/{artist_id}")
def delete_artist(artist_id: int, db: Session = Depends(get_db)) -> dict[str, str]:
    repository = ArtistRepository(db)
    artist = repository.get_by_id(artist_id)
    if not artist:
        raise HTTPException(status_code=404, detail="Artist not found.")
    repository.delete_artist(artist)
    db.commit()
    return {"status": "deleted"}
