from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    app_name: str = "concert-tracker"
    database_url: str = "sqlite:///./concert_tracker.db"
    log_level: str = "INFO"

    default_region: str = "CA"
    default_country: str = "US"
    default_exclude_festivals: bool = True
    tier1_us_wide_default: bool = True
    spotify_import_limit: int = 10
    sync_cron_hours: int = 6
    daily_digest_hour: int = 8

    spotify_client_id: str = Field(default="")
    spotify_client_secret: str = Field(default="")
    spotify_redirect_uri: str = Field(default="http://127.0.0.1:8000/api/v1/auth/spotify/callback")

    ticketmaster_api_key: str = Field(default="")
    seatgeek_client_id: str = Field(default="")
    seatgeek_client_secret: str = Field(default="")
    bandsintown_app_id: str = Field(default="")

    sendgrid_api_key: str = Field(default="")
    sendgrid_from_email: str = Field(default="")

    alert_email_to: str = Field(default="")

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
