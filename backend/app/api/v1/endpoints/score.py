"""
Scoring endpoints (v2).

Endpoints:
- POST /api/v1/score            address  -> full multi-category score
- POST /api/v1/score/coord      lat/lng  -> same, but without geocoding (used by map clicks)
- POST /api/v1/score/grid       center+radius+grid -> heatmap grid of scores

Pipeline shared:
1. (Geocode if address)
2. Fetch nearby POIs for every category in parallel
3. Run multi-category scoring engine
4. Return categories + facilities for map rendering
"""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, Request
from loguru import logger

from app.api.deps import (
    get_geocoding_service,
    get_poi_service,
    get_scoring_service,
)
from app.schemas.address import Coordinates
from app.schemas.score import (
    CategoryOut,
    ContributingOut,
    CoordScoreRequest,
    FacilityOut,
    GridCell,
    GridRequest,
    GridResponse,
    ScoreRequest,
    ScoreResponse,
)
from app.services.geocoding_service import GeocodingService
from app.services.poi_service import POIService
from app.services.scoring_service import ScoreBreakdown, ScoringService

router = APIRouter()

# Cap how many facilities we return per category to keep payload light.
PER_CATEGORY_LIMIT = 10


# ---------------------------------------------------------------------------
# /score — address-based (full flow)
# ---------------------------------------------------------------------------

@router.post("", response_model=ScoreResponse)
async def calculate_score(
    request: Request,  # noqa: ARG001
    body: ScoreRequest,
    geo: GeocodingService = Depends(get_geocoding_service),
    poi: POIService = Depends(get_poi_service),
    scorer: ScoringService = Depends(get_scoring_service),
) -> ScoreResponse:
    logger.info("Score request for: {}", body.address)
    geo_result = await geo.geocode(body.address)

    facilities_by_cat = await poi.fetch_all(geo_result.lat, geo_result.lng)
    breakdown = scorer.score(
        facilities_by_cat,
        center_lat=geo_result.lat,
        center_lng=geo_result.lng,
        region_2depth=geo_result.region_2depth,
        region_3depth=geo_result.region_3depth,
    )

    return _to_score_response(
        address=body.address,
        normalized_address=geo_result.normalized_address,
        lat=geo_result.lat,
        lng=geo_result.lng,
        breakdown=breakdown,
    )


# ---------------------------------------------------------------------------
# /score/coord — lat/lng-based (used when user clicks the map)
# ---------------------------------------------------------------------------

@router.post("/coord", response_model=ScoreResponse)
async def calculate_score_by_coord(
    request: Request,  # noqa: ARG001
    body: CoordScoreRequest,
    poi: POIService = Depends(get_poi_service),
    scorer: ScoringService = Depends(get_scoring_service),
    geo: GeocodingService = Depends(get_geocoding_service),
) -> ScoreResponse:
    logger.info("Coord score request: lat={} lng={}", body.lat, body.lng)

    # Reverse-geocode could be added later. For now we leave region empty so
    # district-bonus is skipped; clients still get the POI-based score.
    facilities_by_cat = await poi.fetch_all(body.lat, body.lng)
    breakdown = scorer.score(
        facilities_by_cat,
        center_lat=body.lat,
        center_lng=body.lng,
    )

    return _to_score_response(
        address=f"({body.lat:.5f}, {body.lng:.5f})",
        normalized_address=f"좌표 ({body.lat:.5f}, {body.lng:.5f})",
        lat=body.lat,
        lng=body.lng,
        breakdown=breakdown,
    )


# ---------------------------------------------------------------------------
# /score/grid — heatmap grid
# ---------------------------------------------------------------------------

@router.post("/grid", response_model=GridResponse)
async def calculate_score_grid(
    request: Request,  # noqa: ARG001
    body: GridRequest,
    poi: POIService = Depends(get_poi_service),
    scorer: ScoringService = Depends(get_scoring_service),
) -> GridResponse:
    """
    Compute scores on an N×N grid spanning ±radius_m around the center.

    Heavy: each cell triggers one parallel Kakao fetch for every POI category.
    With 5×5 grid that's ~25 cells. Free Kakao quota is generous but watch
    daily usage. For production we'd cache cells in DB.
    """
    logger.info(
        "Grid score: center=({},{}) radius={}m grid={}x{}",
        body.center_lat, body.center_lng, body.radius_m, body.grid_size, body.grid_size,
    )

    coords = _grid_points(
        body.center_lat, body.center_lng, body.radius_m, body.grid_size
    )

    async def score_one(lat: float, lng: float) -> GridCell:
        facilities = await poi.fetch_all(lat, lng)
        bd = scorer.score(facilities, center_lat=lat, center_lng=lng)
        # Top 3 categories by absolute score for UI hover/legend brevity.
        top = sorted(bd.categories.values(), key=lambda c: -abs(c.score))[:3]
        top_out = [
            CategoryOut(
                code=c.code, label_ko=c.label_ko, icon=c.icon,
                score=c.score,
                contributing=[ContributingOut(**x) for x in c.contributing[:3]],
            )
            for c in top
        ]
        return GridCell(
            lat=lat, lng=lng,
            final_score=bd.final_score, grade=bd.grade,
            top_categories=top_out,
        )

    cells = await asyncio.gather(*[score_one(lat, lng) for lat, lng in coords])

    return GridResponse(
        center=Coordinates(lat=body.center_lat, lng=body.center_lng),
        radius_m=body.radius_m,
        cells=list(cells),
    )


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _to_score_response(
    *,
    address: str,
    normalized_address: str,
    lat: float,
    lng: float,
    breakdown: ScoreBreakdown,
) -> ScoreResponse:
    cats: list[CategoryOut] = []
    for cat in breakdown.categories.values():
        cats.append(
            CategoryOut(
                code=cat.code,
                label_ko=cat.label_ko,
                icon=cat.icon,
                score=cat.score,
                contributing=[ContributingOut(**c) for c in cat.contributing],
            )
        )

    # Flatten + cap facilities for the map; group by category, take top N each.
    per_cat: dict[str, list[FacilityOut]] = {}
    for f in breakdown.nearby_facilities:
        per_cat.setdefault(f.category, []).append(
            FacilityOut(
                category=f.category,
                name=f.name,
                address=f.address,
                lat=f.lat,
                lng=f.lng,
                distance_m=round(f.distance_m, 1),
                place_url=f.place_url,
            )
        )
    flat_nearby: list[FacilityOut] = []
    for facilities in per_cat.values():
        flat_nearby.extend(facilities[:PER_CATEGORY_LIMIT])

    nimby_out = [
        FacilityOut(
            category=f.category,
            name=f.name,
            address=f.address,
            lat=f.lat,
            lng=f.lng,
            distance_m=round(f.distance_m, 1),
            place_url=f.place_url,
        )
        for f in breakdown.nimby_facilities
    ]

    return ScoreResponse(
        address=address,
        normalized_address=normalized_address,
        coordinates=Coordinates(lat=lat, lng=lng),
        final_score=breakdown.final_score,
        grade=breakdown.grade,
        categories=cats,
        nearby_facilities=flat_nearby,
        nimby_facilities=nimby_out,
    )


def _grid_points(
    center_lat: float, center_lng: float, radius_m: int, n: int
) -> list[tuple[float, float]]:
    """
    Build an N×N square grid centered on (center_lat, center_lng) spanning
    ±radius_m. Returns list of (lat, lng).

    Approximations:
    - 1° latitude  ≈ 111,000 m
    - 1° longitude ≈ 111,000 m × cos(lat)
    """
    import math
    if n < 1:
        return []
    lat_span = radius_m / 111_000.0
    lng_span = radius_m / (111_000.0 * math.cos(math.radians(center_lat)))
    step_lat = (2 * lat_span) / (n - 1) if n > 1 else 0
    step_lng = (2 * lng_span) / (n - 1) if n > 1 else 0
    out: list[tuple[float, float]] = []
    for i in range(n):
        for j in range(n):
            out.append((
                center_lat - lat_span + i * step_lat,
                center_lng - lng_span + j * step_lng,
            ))
    return out
