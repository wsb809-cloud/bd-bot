"""Pydantic schemas for the scoring endpoints (v2: multi-category)."""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.schemas.address import AddressRequest, Coordinates


class FacilityOut(BaseModel):
    category: str
    name: str
    address: str | None = None
    lat: float
    lng: float
    distance_m: float
    place_url: str | None = None


class ContributingOut(BaseModel):
    reason: str
    delta: int
    count: int = 1


class CategoryOut(BaseModel):
    code: str          # transport | education | lifestyle | nature | investment | risk
    label_ko: str
    icon: str
    score: int         # may be negative (risk)
    contributing: list[ContributingOut]


class ScoreRequest(AddressRequest):
    pass


class ScoreResponse(BaseModel):
    address: str
    normalized_address: str
    coordinates: Coordinates
    # No bounds — premium areas can exceed 100, heavily NIMBY-loaded areas can go negative.
    final_score: int
    grade: str
    categories: list[CategoryOut]
    nearby_facilities: list[FacilityOut]
    nimby_facilities: list[FacilityOut]


# ----- Heatmap grid -----

class GridRequest(BaseModel):
    center_lat: float
    center_lng: float
    radius_m: int = Field(2000, ge=500, le=8000)
    grid_size: int = Field(5, ge=3, le=7)
    # NOTE: 5x5 = 25 cells × ~15 Kakao calls each ≈ 375 calls. Be mindful of quota.


class GridCell(BaseModel):
    lat: float
    lng: float
    final_score: int
    grade: str
    top_categories: list[CategoryOut]   # subset (top 3) for UI brevity


class GridResponse(BaseModel):
    center: Coordinates
    radius_m: int
    cells: list[GridCell]


# ----- Coordinate-based scoring (used by both heatmap and map clicks) -----

class CoordScoreRequest(BaseModel):
    lat: float
    lng: float
