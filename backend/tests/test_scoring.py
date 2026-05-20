"""Unit tests for the multi-category scoring engine (v2)."""

from __future__ import annotations

from app.services.poi_service import Facility
from app.services.scoring_service import ScoringService, grade_from_score


def _make(cat: str, distance_m: float) -> Facility:
    return Facility(category=cat, name="x", lat=0.0, lng=0.0, distance_m=distance_m)


def test_grade_thresholds():
    assert grade_from_score(220) == "S+"
    assert grade_from_score(160) == "S"
    assert grade_from_score(110) == "A"
    assert grade_from_score(70) == "B"
    assert grade_from_score(25) == "C"
    assert grade_from_score(10) == "D"
    assert grade_from_score(-30) == "D"


def test_zero_score_when_no_facilities():
    svc = ScoringService()
    out = svc.score({}, center_lat=37.0, center_lng=127.0)
    assert out.final_score == 0
    assert out.grade == "C"
    # all categories present, all zero
    assert set(out.categories.keys()) == {
        "transport", "education", "lifestyle", "nature", "investment", "risk"
    }
    for cat in out.categories.values():
        assert cat.score == 0


def test_transport_score_subway_only():
    svc = ScoringService()
    out = svc.score(
        {"subway": [_make("subway", 200)]},
        center_lat=37.0, center_lng=127.0,
    )
    # subway in radius => +25 transport
    assert out.categories["transport"].score == 25
    assert out.final_score >= 25


def test_facilities_outside_radius_dont_count():
    svc = ScoringService()
    out = svc.score(
        {"subway": [_make("subway", 10_000)]},
        center_lat=37.0, center_lng=127.0,
    )
    assert out.categories["transport"].score == 0
    assert out.final_score == 0


def test_nimby_penalty_applied():
    svc = ScoringService()
    out = svc.score(
        {
            "subway": [_make("subway", 200)],          # +25
            "incinerator": [_make("incinerator", 500)],  # -40
        },
        center_lat=37.0, center_lng=127.0,
    )
    assert out.categories["risk"].score == -40
    # No clamping anymore: 25 + (-40) = -15
    assert out.final_score == -15
    assert out.grade == "D"


def test_school_district_bonus_dachi():
    svc = ScoringService()
    out = svc.score(
        {},
        center_lat=37.4979, center_lng=127.0631,
        region_2depth="강남구", region_3depth="대치동",
    )
    # 대치 학군 boost = 35
    assert out.categories["education"].score == 35


def test_gtx_proximity_bonus():
    svc = ScoringService()
    # Coordinates of 삼성역 (GTX-A & C) — should get a boost.
    out = svc.score(
        {},
        center_lat=37.5089, center_lng=127.0631,
    )
    assert out.categories["investment"].score >= 25
    # Reason text should mention GTX.
    reasons = [c["reason"] for c in out.categories["investment"].contributing]
    assert any("GTX" in r for r in reasons)


def test_premium_area_exceeds_100():
    svc = ScoringService()
    out = svc.score(
        {
            "subway": [_make("subway", 100)],
            "bus_stop": [_make("bus_stop", 100)],
            "school": [_make("school", 100)],
            "hospital": [_make("hospital", 100)],
            "park": [_make("park", 100)],
            "hangang": [_make("hangang", 100)],
            "cafe": [_make("cafe", 100), _make("cafe", 200), _make("cafe", 300)],
            "department_store": [_make("department_store", 100)],
            "convenience_store": [_make("convenience_store", 100)],
            "starfield": [_make("starfield", 1000)],
        },
        center_lat=37.5089, center_lng=127.0631,
        region_2depth="강남구", region_3depth="대치동",
    )
    # Premium area should exceed 100 now that the cap is gone.
    assert out.final_score > 100
    assert out.grade in {"S", "S+"}
