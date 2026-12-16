from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class EventUpdate(BaseModel):
    is_favorite: Optional[bool] = None
    is_hidden: Optional[bool] = None
