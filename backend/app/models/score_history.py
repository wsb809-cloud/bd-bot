"""
Score history.

Storing each scoring request enables:
- Repeat-query caching (skip Kakao if we have a recent result)
- Time-series trends per address / area
- Personalization training data (which addresses do users actually score?)
"""

from __future__ import annotations

from geoalchemy2 import Geography
from sqlalchemy import JSON, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class ScoreHistory(Base):
    __tablename__ = "score_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    address: Mapped[str] = mapped_column(String(512), nullable=False, index=True)
    normalized_address: Mapped[str] = mapped_column(String(512), nullable=False)
    location = mapped_column(Geography(geometry_type="POINT", srid=4326), nullable=False)

    total_score: Mapped[int] = mapped_column(Integer, nullable=False)
    grade: Mapped[str] = mapped_column(String(2), nullable=False)
    category_scores: Mapped[dict] = mapped_column(JSON, nullable=False)
    matched_counts: Mapped[dict] = mapped_column(JSON, nullable=False)
