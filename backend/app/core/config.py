"""
Centralized application settings.

Uses pydantic-settings to load configuration from environment variables
(or a `.env` file in local development). All other modules MUST import
configuration via `get_settings()` to keep the codebase environment-agnostic.
"""

from __future__ import annotations

import json
from functools import lru_cache
from typing import Literal

from pydantic import Field, computed_field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class ScoringRule(BaseSettings):
    """Per-category scoring rule. Distances in meters."""

    radius: int
    weight: int
    # Optional bonus when N or more facilities are within the radius.
    # e.g. "multiple cafes nearby = +5"
    bonus_threshold: int | None = None
    bonus_score: int | None = None


# Default scoring configuration (matches the spec in the task description).
DEFAULT_SCORING: dict[str, dict] = {
    "subway":            {"radius": 500,  "weight": 25},
    "school":            {"radius": 700,  "weight": 15},
    "hospital":          {"radius": 1000, "weight": 10},
    "park":              {"radius": 800,  "weight": 10},
    "cafe":              {"radius": 500,  "weight": 5,  "bonus_threshold": 3, "bonus_score": 5},
    "department_store":  {"radius": 1500, "weight": 10},
    "bus_stop":          {"radius": 300,  "weight": 10},
    "convenience_store": {"radius": 300,  "weight": 5},
}


class Settings(BaseSettings):
    """Application settings loaded from environment / .env file."""

    # --- App ---
    APP_NAME: str = "location-score-api"
    APP_ENV: Literal["development", "staging", "production"] = "development"
    LOG_LEVEL: str = "INFO"

    # --- HTTP ---
    # Stored as a comma-separated string in env to avoid pydantic-settings'
    # automatic JSON decoding for list types. Use `CORS_ORIGINS` (computed) to read.
    CORS_ORIGINS_RAW: str = "http://localhost:3000,http://127.0.0.1:3000"

    # --- Database ---
    DATABASE_URL: str = (
        "postgresql+asyncpg://locuser:locpass@localhost:5432/locdb"
    )

    # --- Kakao ---
    KAKAO_REST_API_KEY: str = ""
    KAKAO_API_BASE_URL: str = "https://dapi.kakao.com"

    # --- Rate limiting ---
    RATE_LIMIT_PER_MIN: int = 60

    # --- Scoring ---
    SCORING_CONFIG_JSON: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def CORS_ORIGINS(self) -> list[str]:
        """Parsed list of allowed CORS origins."""
        return [o.strip() for o in self.CORS_ORIGINS_RAW.split(",") if o.strip()]

    @property
    def scoring_rules(self) -> dict[str, dict]:
        """Merge user-provided overrides with default scoring rules."""
        rules = {k: dict(v) for k, v in DEFAULT_SCORING.items()}
        if self.SCORING_CONFIG_JSON:
            try:
                overrides = json.loads(self.SCORING_CONFIG_JSON)
                for k, v in overrides.items():
                    rules.setdefault(k, {}).update(v)
            except json.JSONDecodeError:
                # Fall back silently — log handled in main on startup.
                pass
        return rules


@lru_cache
def get_settings() -> Settings:
    """Singleton accessor (cached). Use this everywhere."""
    return Settings()
