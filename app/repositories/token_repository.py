from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.oauth_token import OAuthToken


class TokenRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, provider: str) -> OAuthToken | None:
        return self.db.scalar(select(OAuthToken).where(OAuthToken.provider == provider))

    def save(
        self,
        *,
        provider: str,
        access_token: str,
        refresh_token: str | None,
        token_type: str | None,
        scope: str | None,
        expires_at,
    ) -> OAuthToken:
        token = self.get(provider)
        if not token:
            token = OAuthToken(provider=provider, access_token=access_token)
            self.db.add(token)
        token.access_token = access_token
        token.refresh_token = refresh_token
        token.token_type = token_type
        token.scope = scope
        token.expires_at = expires_at
        return token
