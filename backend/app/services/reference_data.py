"""
Static reference data: GTX planned stations + famous school districts.

This is intentionally hardcoded for v2. In v3 we'll move this to DB rows
managed via an admin UI / OpenAPI sync job. Coordinates are approximate
(within ~100m for our scoring purposes).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class GtxStation:
    line: str            # "A" | "B" | "C"
    name: str
    lat: float
    lng: float
    status: str = "planned"   # planned | partial-open


# GTX planned stations (as of 2025–2026 plans).
GTX_STATIONS: list[GtxStation] = [
    # GTX-A (partially open)
    GtxStation("A", "운정중앙", 37.7197, 126.7560),
    GtxStation("A", "킨텍스",   37.6692, 126.7497),
    GtxStation("A", "대곡",     37.6378, 126.8118),
    GtxStation("A", "연신내",   37.6196, 126.9217),
    GtxStation("A", "서울역",   37.5547, 126.9707),
    GtxStation("A", "삼성",     37.5089, 127.0631),
    GtxStation("A", "수서",     37.4866, 127.1006),
    GtxStation("A", "성남",     37.4197, 127.1265),
    GtxStation("A", "용인",     37.3349, 127.1062),
    GtxStation("A", "동탄",     37.2008, 127.0986),
    # GTX-B (planned)
    GtxStation("B", "송도",         37.3870, 126.6432),
    GtxStation("B", "인천시청",     37.4561, 126.7050),
    GtxStation("B", "부평",         37.4894, 126.7245),
    GtxStation("B", "부천종합운동장", 37.4731, 126.7635),
    GtxStation("B", "신도림",       37.5089, 126.8911),
    GtxStation("B", "여의도",       37.5219, 126.9244),
    GtxStation("B", "용산",         37.5299, 126.9648),
    GtxStation("B", "서울역",       37.5547, 126.9707),
    GtxStation("B", "청량리",       37.5800, 127.0467),
    GtxStation("B", "망우",         37.5970, 127.0935),
    GtxStation("B", "별내",         37.6502, 127.1289),
    GtxStation("B", "평내호평",     37.6592, 127.2444),
    GtxStation("B", "마석",         37.6517, 127.3127),
    # GTX-C (planned)
    GtxStation("C", "덕정",     37.8264, 127.0566),
    GtxStation("C", "의정부",   37.7383, 127.0438),
    GtxStation("C", "창동",     37.6533, 127.0473),
    GtxStation("C", "광운대",   37.6230, 127.0596),
    GtxStation("C", "청량리",   37.5800, 127.0467),
    GtxStation("C", "삼성",     37.5089, 127.0631),
    GtxStation("C", "양재",     37.4842, 127.0345),
    GtxStation("C", "과천",     37.4292, 126.9876),
    GtxStation("C", "금정",     37.3724, 126.9434),
    GtxStation("C", "수원",     37.2660, 126.9999),
    GtxStation("C", "상록수",   37.3032, 126.8650),
]


# Famous school districts (학군). We match by region_2depth + region_3depth.
# Score boost is added to the "education" category.
@dataclass(slots=True, frozen=True)
class SchoolDistrict:
    sigungu: str          # e.g. "강남구" — region_2depth_name
    dong: str | None       # e.g. "대치동" — region_3depth_name (optional; None = match sigungu only)
    label: str            # 표시용
    boost: int            # education category boost


FAMOUS_SCHOOL_DISTRICTS: list[SchoolDistrict] = [
    SchoolDistrict("강남구", "대치동",      "대치 학군",       35),
    SchoolDistrict("양천구", "목동",        "목동 학군",       30),
    SchoolDistrict("양천구", "신정동",      "목동 인근 학군",   20),
    SchoolDistrict("노원구", "중계동",      "중계 학군",       25),
    SchoolDistrict("성남시 분당구", "정자동", "분당 정자 학군",  25),
    SchoolDistrict("성남시 분당구", "수내동", "분당 수내 학군",  25),
    SchoolDistrict("성남시 분당구", "서현동", "분당 서현 학군",  20),
    SchoolDistrict("고양시 일산서구", "후곡", "일산 후곡 학군",  20),
    SchoolDistrict("안양시 동안구", "평촌동", "평촌 학군",      20),
    SchoolDistrict("강남구", None,         "강남구",          15),
    SchoolDistrict("서초구", None,         "서초구",          15),
    SchoolDistrict("송파구", None,         "송파구",          10),
]


def find_school_district_boost(
    region_2depth: str | None,
    region_3depth: str | None,
) -> tuple[int, str | None]:
    """Return (boost, label). Prefers most specific (dong) match."""
    if not region_2depth:
        return 0, None

    # Most specific match wins (dong-level), fall back to sigungu-only.
    for d in FAMOUS_SCHOOL_DISTRICTS:
        if d.dong is None:
            continue
        if d.sigungu in region_2depth and region_3depth and d.dong in region_3depth:
            return d.boost, d.label

    for d in FAMOUS_SCHOOL_DISTRICTS:
        if d.dong is None and d.sigungu in region_2depth:
            return d.boost, d.label

    return 0, None


# ----------------------------------------------------------------------
# 5대 업무지구 (Business Hubs) — used for the transport category.
#
# We *estimate* public-transit time (NOT straight-line):
#   - If origin has a subway station within ~500m → fast track
#     (avg subway speed 35 km/h + 12min walk/transfer buffer)
#   - Else → slow track (avg 22 km/h + 22min buffer, simulating
#     bus-then-subway + extra waiting)
#
# This is intentionally a heuristic. Real env-aware transit time
# requires ODSay API (Phase 3). The heuristic captures the most
# important real-world difference: whether you live near a subway.
# ----------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class BusinessHub:
    code: str        # GBD / CBD / YBD / BBD / PBD
    name: str        # 표시용
    lat: float
    lng: float


BUSINESS_HUBS: list[BusinessHub] = [
    BusinessHub("GBD", "강남 (GBD)",   37.4979, 127.0276),  # 강남역 - 최대 업무지구
    BusinessHub("CBD", "광화문 (CBD)", 37.5759, 126.9768),  # 광화문/시청 - 도심
    BusinessHub("YBD", "여의도 (YBD)", 37.5217, 126.9244),  # 여의도역 - 금융
    BusinessHub("BBD", "분당 (BBD)",   37.3672, 127.1086),  # 정자역 - 분당 핵심
    BusinessHub("PBD", "판교 (PBD)",   37.3947, 127.1112),  # 판교역 - IT
]


def estimated_transit_minutes(
    lat: float, lng: float, hub: BusinessHub, has_close_subway: bool
) -> float:
    """Heuristic public-transit time estimate to a hub, in minutes."""
    from app.utils.distance import haversine_m

    d_km = haversine_m(lat, lng, hub.lat, hub.lng) / 1000.0
    if has_close_subway:
        # Subway-mode: 35 km/h avg + 12 min walk/transfer
        return (d_km / 35.0) * 60.0 + 12.0
    # Bus-then-subway mode: 22 km/h avg + 22 min waiting/walking/transfer
    return (d_km / 22.0) * 60.0 + 22.0


def best_hub_transit_bonus(
    lat: float, lng: float, has_close_subway: bool
) -> tuple[int, str | None, dict[str, int]]:
    """
    Score by *fastest* hub among 5 business districts.

    Returns (boost, label, per_hub_minutes_dict).
    Bands (in estimated minutes):
        ≤ 20  → +30  (전철 한두 정거장 / 도보 출퇴근)
        ≤ 35  → +22  (출퇴근 황금구간)
        ≤ 50  → +14  (일반 출퇴근권)
        ≤ 75  → +6   (가능하지만 멀음)
        > 75  → 0
    """
    if not BUSINESS_HUBS:
        return 0, None, {}

    times: dict[str, int] = {}
    best_t = float("inf")
    best_hub: BusinessHub | None = None
    for hub in BUSINESS_HUBS:
        t = estimated_transit_minutes(lat, lng, hub, has_close_subway)
        times[hub.code] = int(round(t))
        if t < best_t:
            best_t = t
            best_hub = hub

    if best_hub is None:
        return 0, None, times

    if best_t <= 20:
        boost = 30
    elif best_t <= 35:
        boost = 22
    elif best_t <= 50:
        boost = 14
    elif best_t <= 75:
        boost = 6
    else:
        return 0, None, times

    mode = "지하철 인접" if has_close_subway else "지하철 부재 → 환승 페널티"
    label = f"{best_hub.name} 추정 약 {int(round(best_t))}분 ({mode})"
    return boost, label, times


def _fmt_km(meters: float) -> str:
    if meters < 1000:
        return f"{int(meters)}m"
    return f"{meters / 1000:.1f}km"
