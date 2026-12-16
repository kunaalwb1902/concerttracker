from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class ArtistSuggestionResponse(BaseModel):
    name: str
    spotify_id: Optional[str]
    source: str
    image_url: Optional[str] = None
    subtitle: str = ""
