"""Unit tests for the Haversine helper."""

from __future__ import annotations

import math

from app.utils.distance import haversine_m


def test_zero_distance():
    assert haversine_m(37.5, 127.0, 37.5, 127.0) == 0.0


def test_known_distance_gangnam_to_yeoksam():
    # 강남역 ↔ 역삼역 distance is ~830m on the ground.
    d = haversine_m(37.4979, 127.0276, 37.5006, 127.0364)
    assert 700 < d < 950


def test_symmetry():
    a = haversine_m(37.0, 127.0, 37.7, 127.5)
    b = haversine_m(37.7, 127.5, 37.0, 127.0)
    assert math.isclose(a, b)
