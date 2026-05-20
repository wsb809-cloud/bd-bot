"""
Scoring engine v2 — multi-category with NIMBY penalties and PIMFY bonuses.

We aggregate raw POI hits into 6 high-level categories:
- 교통 (transport)
- 교육 (education)
- 생활 (lifestyle)
- 자연 (nature)
- 투자 (investment)
- 리스크 (risk, NEGATIVE)

Plus location-derived bonuses:
- GTX station proximity (investment)
- Famous school district (education)

Design notes
------------
* Pure functions — no I/O. Trivially unit-testable, reusable in batch jobs.
* Each POI rule is "if any facility within radius, award weight".
  Density bonus if a threshold is met.
* The risk category accumulates *negative* points; the final score
  clamps to [0, 100] so a great location with one funeral home nearby
  doesn't go absurdly negative — but every point lost shows in the
  risk breakdown so users can see what dragged it down.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

from app.services.poi_service import Facility
from app.services.reference_data import (
    GTX_STATIONS,
    best_hub_transit_bonus,
    find_school_district_boost,
)
from app.utils.distance import haversine_m

# Threshold for "subway is within walking distance of the origin",
# used by the transit-time estimator.
CLOSE_SUBWAY_RADIUS_M = 500


# ----------------------------------------------------------------------
# Configurable scoring rules (could be moved to DB later).
# ----------------------------------------------------------------------

@dataclass(slots=True, frozen=True)
class POIRule:
    poi_category: str
    aggregate: str       # which top-level bucket: transport / education / ...
    radius: int          # meters
    weight: int          # positive => bonus, negative => penalty
    bonus_threshold: int | None = None
    bonus_score: int | None = None


# Aggregate bucket metadata for the UI.
AGGREGATES = {
    "transport":  {"label_ko": "교통",   "icon": "🚇", "max": 50},
    "education":  {"label_ko": "교육",   "icon": "🎓", "max": 60},
    "lifestyle":  {"label_ko": "생활",   "icon": "🏪", "max": 40},
    "nature":     {"label_ko": "자연",   "icon": "🌳", "max": 50},
    "investment": {"label_ko": "투자",   "icon": "📈", "max": 60},
    "risk":       {"label_ko": "리스크", "icon": "⚠️", "max": 0},   # max=0 because all penalties
}

# Default rule book.
DEFAULT_RULES: list[POIRule] = [
    # ---- Transport ----
    POIRule("subway",           "transport", radius=500,  weight=25),
    POIRule("bus_stop",         "transport", radius=300,  weight=10),
    POIRule("express_bus",      "transport", radius=800,  weight=15),  # 광역버스(빨간버스)
    # ---- Education ----
    POIRule("school",           "education", radius=700,  weight=15),
    POIRule("academy_zone",     "education", radius=500,  weight=5, bonus_threshold=10, bonus_score=10),
    # ---- Lifestyle ----
    POIRule("hospital",         "lifestyle", radius=1000, weight=10),
    # 스타벅스: 부동산 선호 지표로 영향력 큼 — 가중치 + 밀집 보너스 강화
    POIRule("cafe",             "lifestyle", radius=600,  weight=10, bonus_threshold=2, bonus_score=8),
    POIRule("department_store", "lifestyle", radius=1500, weight=10),
    POIRule("convenience_store","lifestyle", radius=300,  weight=5),
    # 은행 PB센터: 부유 지역 지표
    POIRule("pb_center",        "lifestyle", radius=1500, weight=10, bonus_threshold=2, bonus_score=5),
    # ---- Nature ----
    POIRule("park",             "nature",    radius=800,  weight=10),
    POIRule("hangang",          "nature",    radius=2000, weight=40),  # 한강뷰 프리미엄
    # ---- Investment ----
    POIRule("starfield",        "investment", radius=5000, weight=20),
    # GTX bonus is added separately (distance-based, not POI-based)
    # ---- Risk (NIMBY, all negative) ----
    POIRule("incinerator",      "risk", radius=1000, weight=-40),
    POIRule("prison",           "risk", radius=2000, weight=-50),
    POIRule("funeral",          "risk", radius=500,  weight=-10),
    POIRule("factory",          "risk", radius=500,  weight=-25),
]


# Grade thresholds (post-cap-removal).
# The theoretical positive max is ~260; risk can pull final to negative.
GRADE_THRESHOLDS = [
    ("S+", 200),
    ("S",  150),
    ("A",  100),
    ("B",  60),
    ("C",  20),
    ("D",  -9999),  # everything below 20 incl. negative
]


def grade_from_score(score: int) -> str:
    for letter, threshold in GRADE_THRESHOLDS:
        if score >= threshold:
            return letter
    return "D"


# ----------------------------------------------------------------------
# Result types
# ----------------------------------------------------------------------

@dataclass(slots=True)
class CategoryBreakdown:
    code: str                       # e.g. "transport"
    label_ko: str                   # e.g. "교통"
    icon: str
    score: int                      # can be negative for risk
    contributing: list[dict] = field(default_factory=list)
    # contributing entries: {"reason": str, "delta": int}


@dataclass(slots=True)
class ScoreBreakdown:
    final_score: int
    grade: str
    categories: dict[str, CategoryBreakdown]
    nearby_facilities: list[Facility]
    nimby_facilities: list[Facility]


# ----------------------------------------------------------------------
# Engine
# ----------------------------------------------------------------------

class ScoringService:
    def __init__(self, rules: list[POIRule] | None = None) -> None:
        self._rules = rules or DEFAULT_RULES

    def score(
        self,
        facilities_by_cat: dict[str, list[Facility]],
        *,
        center_lat: float,
        center_lng: float,
        region_2depth: str | None = None,
        region_3depth: str | None = None,
    ) -> ScoreBreakdown:
        # Initialize every aggregate at 0.
        breakdown: dict[str, CategoryBreakdown] = {
            code: CategoryBreakdown(
                code=code,
                label_ko=meta["label_ko"],
                icon=meta["icon"],
                score=0,
            )
            for code, meta in AGGREGATES.items()
        }

        # ----- 1) Apply POI-based rules -----
        for rule in self._rules:
            facilities: Iterable[Facility] = facilities_by_cat.get(rule.poi_category, [])
            in_radius = [f for f in facilities if f.distance_m <= rule.radius]
            if not in_radius:
                continue

            cat = breakdown[rule.aggregate]
            cat.score += rule.weight
            cat.contributing.append({
                "reason": f"{_label_for(rule.poi_category)} 반경 {rule.radius}m 내",
                "delta": rule.weight,
                "count": len(in_radius),
            })

            if (
                rule.bonus_threshold is not None
                and rule.bonus_score
                and len(in_radius) >= rule.bonus_threshold
            ):
                cat.score += rule.bonus_score
                cat.contributing.append({
                    "reason": f"{_label_for(rule.poi_category)} 밀집 (+{rule.bonus_score})",
                    "delta": rule.bonus_score,
                    "count": len(in_radius),
                })

        # ----- 2) GTX station proximity (investment) -----
        gtx_boost, gtx_label = _gtx_boost(center_lat, center_lng)
        if gtx_boost:
            breakdown["investment"].score += gtx_boost
            breakdown["investment"].contributing.append({
                "reason": gtx_label,
                "delta": gtx_boost,
                "count": 1,
            })

        # ----- 2b) 5대 업무지구 추정 환승시간 (transport) -----
        # 출발지에 가까운 지하철역이 있으면 빠른 평균속도(35km/h + 12min 버퍼)
        # 없으면 느린 평균속도(22km/h + 22min 버퍼)로 환승 페널티를 시뮬레이션.
        subway_facilities = facilities_by_cat.get("subway", [])
        has_close_subway = any(
            f.distance_m <= CLOSE_SUBWAY_RADIUS_M for f in subway_facilities
        )
        hub_boost, hub_label, hub_times = best_hub_transit_bonus(
            center_lat, center_lng, has_close_subway
        )
        if hub_boost:
            breakdown["transport"].score += hub_boost
            breakdown["transport"].contributing.append({
                "reason": hub_label,
                "delta": hub_boost,
                "count": 1,
            })
        # 디버그/투명성: 모든 hub의 추정시간을 메타로 노출
        breakdown["transport"].contributing.append({
            "reason": (
                "업무지구별 추정시간(분): "
                + ", ".join(f"{k} {v}" for k, v in hub_times.items())
            ),
            "delta": 0,
            "count": 1,
        })

        # ----- 3) Famous school district (education) -----
        sd_boost, sd_label = find_school_district_boost(region_2depth, region_3depth)
        if sd_boost:
            breakdown["education"].score += sd_boost
            breakdown["education"].contributing.append({
                "reason": f"명문 학군: {sd_label}",
                "delta": sd_boost,
                "count": 1,
            })

        # ----- 4) Final score = pure sum (no cap; negatives allowed) -----
        # Removing the 100-cap lets premium areas score >100 and lets
        # heavily-NIMBYed areas drop below 0, giving more signal.
        final = sum(cat.score for cat in breakdown.values())

        nearby = [
            f for cat_facilities in facilities_by_cat.values()
            for f in cat_facilities
        ]
        nimby = [f for f in nearby if _is_nimby(f.category)]

        return ScoreBreakdown(
            final_score=final,
            grade=grade_from_score(final),
            categories=breakdown,
            nearby_facilities=nearby,
            nimby_facilities=nimby,
        )


# ----------------------------------------------------------------------
# Helpers
# ----------------------------------------------------------------------

_POI_LABELS = {
    "subway": "지하철역",
    "bus_stop": "버스정류장",
    "express_bus": "광역버스",
    "school": "초등학교",
    "academy_zone": "학원가",
    "hospital": "병원",
    "cafe": "스타벅스",
    "department_store": "백화점",
    "convenience_store": "편의점",
    "park": "공원",
    "hangang": "한강공원",
    "starfield": "스타필드",
    "pb_center": "은행 PB센터",
    "incinerator": "소각장",
    "prison": "교도소",
    "funeral": "장례식장",
    "factory": "산업단지",
}


def _label_for(cat: str) -> str:
    return _POI_LABELS.get(cat, cat)


def _is_nimby(cat: str) -> bool:
    return cat in {"incinerator", "prison", "funeral", "factory"}


def _gtx_boost(lat: float, lng: float) -> tuple[int, str | None]:
    """Return (boost, label) for the nearest GTX station within 2 km."""
    nearest_d = float("inf")
    nearest = None
    for s in GTX_STATIONS:
        d = haversine_m(lat, lng, s.lat, s.lng)
        if d < nearest_d:
            nearest_d = d
            nearest = s
    if nearest is None:
        return 0, None
    if nearest_d <= 500:
        return 40, f"GTX-{nearest.line} {nearest.name}역 {int(nearest_d)}m"
    if nearest_d <= 1000:
        return 25, f"GTX-{nearest.line} {nearest.name}역 {int(nearest_d)}m"
    if nearest_d <= 2000:
        return 10, f"GTX-{nearest.line} {nearest.name}역 {int(nearest_d)}m"
    return 0, None
