"""Aggregate v1 router."""

from __future__ import annotations

from fastapi import APIRouter

from app.api.v1.endpoints import address, health, score

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(address.router, prefix="/address", tags=["address"])
api_router.include_router(score.router, prefix="/score", tags=["score"])
