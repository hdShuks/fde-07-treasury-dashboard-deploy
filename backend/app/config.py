from __future__ import annotations

import os
from dataclasses import dataclass, field
from urllib.parse import quote_plus


def database_url_from_env() -> str:
    """DATABASE_URL wins. Otherwise build it from DB_* parts (how ECS injects the RDS secret). Falls back to SQLite."""
    if url := os.getenv("DATABASE_URL"):
        return url
    host = os.getenv("DB_HOST")
    if host:
        user = quote_plus(os.getenv("DB_USER", "treasury"))
        pwd = quote_plus(os.getenv("DB_PASSWORD", ""))
        return f"postgresql+psycopg://{user}:{pwd}@{host}:{os.getenv('DB_PORT', '5432')}/{os.getenv('DB_NAME', 'treasury')}"
    return "sqlite:///./treasury.db"


@dataclass(frozen=True)
class Settings:
    app_env: str = field(default_factory=lambda: os.getenv("APP_ENV", "local"))
    database_url: str = field(default_factory=lambda: database_url_from_env())
    version: str = field(default_factory=lambda: os.getenv("APP_VERSION", "dev"))
    # Alert thresholds (policy values for the fictional client, not real bank limits)
    min_reserve_ratio: float = field(default_factory=lambda: float(os.getenv("MIN_RESERVE_RATIO", "1.00")))
    min_liquidity_days: float = field(default_factory=lambda: float(os.getenv("MIN_LIQUIDITY_DAYS", "5")))
    max_attestation_age_days: int = field(default_factory=lambda: int(os.getenv("MAX_ATTESTATION_AGE_DAYS", "35")))
    seed_demo_data: bool = field(default_factory=lambda: os.getenv("SEED_DEMO_DATA", "true").lower() == "true")


def get_settings() -> Settings:
    return Settings()
