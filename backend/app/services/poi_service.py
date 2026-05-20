"""
POI (Point of Interest) discovery.

Given a center coordinate, fetch nearby facilities for each scoring
category in parallel via Kakao Local API.

Category strategy:
- Most categories map cleanly to a Kakao category_group_code.
- Some (Starbucks, schools-elementary-only, parks, NIMBY items) need keyword
  search because the category code is too broad or doesn't exist.

v2 additions
------------
- NIMBY (혐오시설) categories — fed into the "risk" aggregate later.
- PIMFY (선호시설) keywords — feed into "investment" / "nature" aggregates.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass

from loguru import logger

from app.services.kakao_client import KakaoClient
from app.utils.distance import haversine_m


@dataclass(slots=True)
class Facility:
    category: str       # internal category key (subway, school, …)
    name: str
    lat: float
    lng: float
    distance_m: float
    address: str | None = None
    place_url: str | None = None
    raw_category: str | None = None  # Kakao's category_name


# Mapping from our internal category -> Kakao search strategy.
# "mode": "code" uses category_group_code; "keyword" uses keyword search.
# "is_negative": True means this facility *penalizes* the score (NIMBY).
CATEGORY_STRATEGY: dict[str, dict] = {
    # ---- Positive POIs ----
    "subway":            {"mode": "code",    "value": "SW8",       "radius": 1500, "is_negative": False},
    "school":            {"mode": "keyword", "value": "초등학교",   "radius": 1500, "is_negative": False},
    "hospital":          {"mode": "code",    "value": "HP8",       "radius": 1500, "is_negative": False},
    "park":              {"mode": "keyword", "value": "공원",       "radius": 1500, "is_negative": False},
    "cafe":              {"mode": "keyword", "value": "스타벅스",   "radius": 1000, "is_negative": False},
    "department_store":  {"mode": "code",    "value": "MT1",       "radius": 2000, "is_negative": False},
    "bus_stop":          {"mode": "keyword", "value": "버스정류장", "radius": 500,  "is_negative": False},
    "express_bus":       {"mode": "keyword", "value": "광역버스",   "radius": 800,  "is_negative": False},
    "convenience_store": {"mode": "code",    "value": "CS2",       "radius": 500,  "is_negative": False},
    # ---- PIMFY (positive premium keywords) ----
    "starfield":         {"mode": "keyword", "value": "스타필드",   "radius": 5000, "is_negative": False},
    "hangang":           {"mode": "keyword", "value": "한강공원",   "radius": 2000, "is_negative": False},
    "academy_zone":      {"mode": "code",    "value": "AC5",       "radius": 500,  "is_negative": False},  # 학원가 밀도
    "pb_center":         {"mode": "keyword", "value": "PB센터",     "radius": 1500, "is_negative": False},  # 은행 PB센터 (부유 지표)
    # ---- NIMBY (negative) ----
    "incinerator":       {"mode": "keyword", "value": "소각장",     "radius": 2000, "is_negative": True},
    "prison":            {"mode": "keyword", "value": "교도소",     "radius": 3000, "is_negative": True},
    "funeral":           {"mode": "keyword", "value": "장례식장",   "radius": 1000, "is_negative": True},
    "factory":           {"mode": "keyword", "value": "산업단지",   "radius": 1500, "is_negative": True},
}


class POIService:
    def __init__(self, kakao: KakaoClient) -> None:
        self._kakao = kakao

    async def fetch_all(
        self,
        lat: float,
        lng: float,
        *,
        radius_override: dict[str, int] | None = None,
        categories: list[str] | None = None,
    ) -> dict[str, list[Facility]]:
        """Fetch POIs for every (or selected) category concurrently."""
        active = categories or list(CATEGORY_STRATEGY.keys())
        tasks = []
        for cat in active:
            strategy = CATEGORY_STRATEGY[cat]
            radius = (radius_override or {}).get(cat, strategy["radius"])
            tasks.append(self._fetch_category(cat, strategy, lat, lng, radius))

        results = await asyncio.gather(*tasks, return_exceptions=True)
        out: dict[str, list[Facility]] = {}
        for cat, result in zip(active, results, strict=True):
            if isinstance(result, Exception):
                logger.warning("POI fetch failed for {}: {}", cat, result)
                out[cat] = []
            else:
                out[cat] = result
        return out

    async def _fetch_category(
        self, cat: str, strategy: dict, lat: float, lng: float, radius: int
    ) -> list[Facility]:
        if strategy["mode"] == "code":
            docs = await self._kakao.search_category(
                strategy["value"], lng=lng, lat=lat, radius=radius
            )
        else:
            docs = await self._kakao.search_keyword(
                strategy["value"], lng=lng, lat=lat, radius=radius
            )

        facilities: list[Facility] = []
        for d in docs:
            try:
                f_lat = float(d["y"])
                f_lng = float(d["x"])
            except (KeyError, ValueError):
                continue
            facilities.append(
                Facility(
                    category=cat,
                    name=d.get("place_name", "Unknown"),
                    lat=f_lat,
                    lng=f_lng,
                    distance_m=haversine_m(lat, lng, f_lat, f_lng),
                    address=d.get("road_address_name") or d.get("address_name"),
                    place_url=d.get("place_url"),
                    raw_category=d.get("category_name"),
                )
            )
        facilities.sort(key=lambda f: f.distance_m)
        return facilities
