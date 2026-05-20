"""
Geocoding service: address text -> (lat, lng, normalized address).

Wraps the KakaoClient and presents a small, stable interface used by
the rest of the application. If we later switch to VWorld or a self-hosted
geocoder, only this module needs to change.
"""

from __future__ import annotations

from dataclasses import dataclass

from loguru import logger

from app.services.kakao_client import KakaoClient


@dataclass(slots=True)
class GeocodeResult:
    lat: float
    lng: float
    normalized_address: str
    road_address: str | None
    region_1depth: str | None
    region_2depth: str | None
    region_3depth: str | None
    raw: dict


class GeocodingService:
    def __init__(self, kakao: KakaoClient) -> None:
        self._kakao = kakao

    async def geocode(self, address: str) -> GeocodeResult:
        logger.debug("Geocoding address: {}", address)
        doc = await self._kakao.geocode(address)

        # Kakao returns either a road_address or an address (지번) block (or both).
        # Latitude is `y`, longitude is `x` (per Kakao convention).
        lat = float(doc["y"])
        lng = float(doc["x"])
        normalized = doc.get("address_name") or address
        road = (doc.get("road_address") or {}).get("address_name")

        base = doc.get("address") or doc.get("road_address") or {}
        return GeocodeResult(
            lat=lat,
            lng=lng,
            normalized_address=normalized,
            road_address=road,
            region_1depth=base.get("region_1depth_name"),
            region_2depth=base.get("region_2depth_name"),
            region_3depth=base.get("region_3depth_name"),
            raw=doc,
        )
