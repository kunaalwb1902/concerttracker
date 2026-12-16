from collections.abc import Generator

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.db.base import Base


settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, future=True, connect_args=connect_args)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)


def init_db() -> None:
    from app.models import alert, artist, discovery_task, event, oauth_token, price_snapshot, pulse_item, reminder, sync_log  # noqa: F401

    Base.metadata.create_all(bind=engine)
    _apply_lightweight_migrations()


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _apply_lightweight_migrations() -> None:
    inspector = inspect(engine)
    with engine.begin() as connection:
        if "events" in inspector.get_table_names():
            columns = {column["name"] for column in inspector.get_columns("events")}
            if "is_hidden" not in columns:
                connection.execute(text("ALTER TABLE events ADD COLUMN is_hidden BOOLEAN DEFAULT 0"))
            if "is_favorite" not in columns:
                connection.execute(text("ALTER TABLE events ADD COLUMN is_favorite BOOLEAN DEFAULT 0"))
            if "min_price" not in columns:
                connection.execute(text("ALTER TABLE events ADD COLUMN min_price FLOAT"))
            if "max_price" not in columns:
                connection.execute(text("ALTER TABLE events ADD COLUMN max_price FLOAT"))
            if "price_currency" not in columns:
                connection.execute(text("ALTER TABLE events ADD COLUMN price_currency VARCHAR(16)"))
            if "price_fees_known" not in columns:
                connection.execute(text("ALTER TABLE events ADD COLUMN price_fees_known BOOLEAN DEFAULT 0"))
            if "price_last_updated" not in columns:
                connection.execute(text("ALTER TABLE events ADD COLUMN price_last_updated DATETIME"))
            if "last_observed_at" not in columns:
                connection.execute(text("ALTER TABLE events ADD COLUMN last_observed_at DATETIME"))
            connection.execute(
                text("UPDATE events SET last_observed_at = COALESCE(last_observed_at, created_at, announcement_detected_at)")
            )
        if "artists" in inspector.get_table_names():
            artist_columns = {column["name"] for column in inspector.get_columns("artists")}
            if "image_url" not in artist_columns:
                connection.execute(text("ALTER TABLE artists ADD COLUMN image_url VARCHAR(500)"))
            if "first_observed_at" not in artist_columns:
                connection.execute(text("ALTER TABLE artists ADD COLUMN first_observed_at DATETIME"))
            if "last_observed_at" not in artist_columns:
                connection.execute(text("ALTER TABLE artists ADD COLUMN last_observed_at DATETIME"))
            if "last_observed_source" not in artist_columns:
                connection.execute(text("ALTER TABLE artists ADD COLUMN last_observed_source VARCHAR(64)"))
            connection.execute(
                text(
                    "UPDATE artists SET first_observed_at = COALESCE(first_observed_at, created_at), "
                    "last_observed_at = COALESCE(last_observed_at, updated_at, created_at)"
                )
            )
        if "artist_sources" in inspector.get_table_names():
            source_columns = {column["name"] for column in inspector.get_columns("artist_sources")}
            if "last_observed_at" not in source_columns:
                connection.execute(text("ALTER TABLE artist_sources ADD COLUMN last_observed_at DATETIME"))
            connection.execute(
                text("UPDATE artist_sources SET last_observed_at = COALESCE(last_observed_at, created_at)")
            )
