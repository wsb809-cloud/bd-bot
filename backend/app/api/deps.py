"""Shared FastAPI dependencies.

Each `get_*` function returns a service instance with its dependencies wired up.
They are used via `Depends(get_*)` in route signatures.
"""

from __future__ import annotations

from app.services.geocoding_service import GeocodingService
from app.services.kakao_client import get_kakao_client
from app.services.poi_service import POIService
from app.services.scoring_service import ScoringService


def get_geocoding_service() -> GeocodingService:
    return GeocodingService(get_kakao_client())


def get_poi_service() -> POIService:
    return POIService(get_kakao_client())


def get_scoring_service() -> ScoringService:
    return ScoringService()
