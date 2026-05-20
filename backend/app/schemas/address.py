"""Pydantic schemas for address/geocoding endpoints."""

from __future__ import annotations

from pydantic import BaseModel, Field


class AddressRequest(BaseModel):
    address: str = Field(..., min_length=2, examples=["서울특별시 강남구 테헤란로 152"])


class Coordinates(BaseModel):
    lat: float
    lng: float


class GeocodeResponse(BaseModel):
    address: str
    normalized_address: str
    road_address: str | None = None
    coordinates: Coordinates
    region_1depth: str | None = None
    region_2depth: str | None = None
    region_3depth: str | None = None
