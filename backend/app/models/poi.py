"""
POI cache table.

We mirror Kakao API results here so that:
- Repeated requests for the same neighborhood are served from the DB
  instead of re-hitting Kakao (which has daily quotas).
- We can run batch jobs (e.g. nightly heatmap generation) over POIs
  using PostGIS spatial indexes.

`location` uses `geography(Point, 4326)` so that `ST_DWithin(location, p, meters)`
works in meters directly without manual projection.
"""

from __future__ import annotations

from geoalchemy2 import Geography
from sqlalchemy import Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class POI(Base):
    __tablename__ = "pois"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str | None] = mapped_column(String(512))
    external_id: Mapped[str | None] = mapped_column(String(64), index=True)
    location = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=False)

    __table_args__ = (
        Index("ix_pois_location", "location", postgresql_using="gist"),
    )
