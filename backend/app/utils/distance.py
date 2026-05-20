"""
Geospatial distance utilities.

We implement the Haversine formula in pure Python for two reasons:
1. It avoids a DB round-trip for the simple "point-to-point in meters" case.
2. It lets the scoring engine work with results from external APIs
   (Kakao) that return raw lat/lng without geometry types.

For larger-scale neighborhood queries we rely on PostGIS `ST_DWithin`
on a `geography(Point, 4326)` column (see db/init.sql).
"""

from __future__ import annotations

from math import asin, cos, radians, sin, sqrt

EARTH_RADIUS_M = 6_371_000.0


def haversine_m(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    """Great-circle distance in meters between two WGS84 points."""
    rlat1, rlat2 = radians(lat1), radians(lat2)
    dlat = rlat2 - rlat1
    dlng = radians(lng2 - lng1)

    a = sin(dlat / 2) ** 2 + cos(rlat1) * cos(rlat2) * sin(dlng / 2) ** 2
    c = 2 * asin(sqrt(a))
    return EARTH_RADIUS_M * c
