from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    shop_name: str = "Mrvica"
    timezone: str = "Europe/Belgrade"

    # Cloudflare Turnstile. Empty secret disables verification (dev only).
    turnstile_sitekey: str = ""
    turnstile_secret: str = ""

    # Notification channels. Any configured channel is used; at least one is expected in prod.
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    viber_auth_token: str = ""
    viber_receiver_id: str = ""

    # Secret for GET /api/orders/{no}/status (Bearer). Empty disables the endpoint (404).
    status_token: str = ""

    data_dir: Path = BASE_DIR / "data"
    catalog_path: Path = BASE_DIR / "catalog.json"
    static_dir: Path = BASE_DIR / "static"

    # Business rules
    delivery_fee: int = 500
    advance_ratio: float = 0.3
    min_lead_days: int = 2
    max_days_ahead: int = 90
    open_hour: int = 9
    close_hour: int = 19

    # Limits
    max_photo_mb: int = 5
    max_body_mb: int = 6
    rate_limit_count: int = 5
    rate_limit_window_s: int = 600
    http_timeout_s: float = 10.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
