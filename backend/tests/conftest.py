"""Shared pytest fixtures."""

from __future__ import annotations

import pytest


@pytest.fixture
def gangnam_coord() -> tuple[float, float]:
    """Coordinates for Gangnam Station (lat, lng)."""
    return (37.4979, 127.0276)
