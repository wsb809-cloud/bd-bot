"""Address → coordinate endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request

from app.api.deps import get_geocoding_service
from app.schemas.address import AddressRequest, Coordinates, GeocodeResponse
from app.services.geocoding_service import GeocodingService

router = APIRouter()


@router.post("/geocode", response_model=GeocodeResponse)
async def geocode(
    request: Request,  # noqa: ARG001 — kept for rate-limit context
    body: AddressRequest,
    svc: GeocodingService = Depends(get_geocoding_service),
) -> GeocodeResponse:
    result = await svc.geocode(body.address)
    return GeocodeResponse(
        address=body.address,
        normalized_address=result.normalized_address,
        road_address=result.road_address,
        coordinates=Coordinates(lat=result.lat, lng=result.lng),
        region_1depth=result.region_1depth,
        region_2depth=result.region_2depth,
        region_3depth=result.region_3depth,
    )
