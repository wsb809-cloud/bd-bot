"""
Thin async client around the Kakao Local REST API.

Endpoints used:
- GET /v2/local/search/address.json
    address (string) -> coordinates + matched address records
- GET /v2/local/search/category.json
    category_group_code (string) + x, y, radius -> nearby places

Kakao Category Group Codes we map to:
    MT1 대형마트     CS2 편의점     PS3 어린이집/유치원
    SC4 학교         AC5 학원       PK6 주차장
    OL7 주유소·충전소 SW8 지하철역   BK9 은행
    CT1 문화시설      AG2 중개업소   PO3 공공기관
    AT4 관광명소      AD5 숙박       FD6 음식점
    CE7 카페         HP8 병원       PM9 약국

We avoid raising HTTPException here — we surface typed domain errors
(`ExternalAPIError`, `RateLimitedByUpstreamError`) instead.
"""

from __future__ import annotations

from typing import Any

import httpx
from loguru import logger
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

from app.core.config import get_settings
from app.core.exceptions import (
    AddressNotFoundError,
    ExternalAPIError,
    RateLimitedByUpstreamError,
)

settings = get_settings()


class KakaoClient:
    """Async Kakao Local API client.

    Use as an async context manager or via `await client.aclose()`
    when finished. A shared singleton instance is exposed via `get_kakao_client`.
    """

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        timeout_s: float = 5.0,
    ) -> None:
        self._api_key = api_key or settings.KAKAO_REST_API_KEY
        self._base_url = base_url or settings.KAKAO_API_BASE_URL
        self._timeout = timeout_s

        if not self._api_key:
            logger.warning("KakaoClient initialized without API key.")

        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=self._timeout,
            headers={"Authorization": f"KakaoAK {self._api_key}"},
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> "KakaoClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.aclose()

    # -------------------- Address → coordinates --------------------
    @retry(
        reraise=True,
        retry=retry_if_exception_type(httpx.TransportError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.3, min=0.3, max=2),
    )
    async def geocode(self, address: str) -> dict[str, Any]:
        """Return the first matching geocoding result.

        Raises:
            AddressNotFoundError: When Kakao returns zero matches.
            ExternalAPIError: For any other upstream issue.
        """
        params = {"query": address, "analyze_type": "similar"}
        resp = await self._request("GET", "/v2/local/search/address.json", params=params)
        documents = resp.get("documents", [])
        if not documents:
            raise AddressNotFoundError(
                f"주소를 찾을 수 없습니다: {address}",
                detail={"query": address},
            )
        return documents[0]

    # -------------------- Nearby POI search --------------------
    @retry(
        reraise=True,
        retry=retry_if_exception_type(httpx.TransportError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.3, min=0.3, max=2),
    )
    async def search_category(
        self,
        category_group_code: str,
        lng: float,
        lat: float,
        radius: int,
        size: int = 15,
    ) -> list[dict[str, Any]]:
        """Search POIs by Kakao category code around (lng, lat) within radius (m)."""
        # Kakao API caps radius at 20000m.
        radius = max(0, min(radius, 20000))
        params = {
            "category_group_code": category_group_code,
            "x": lng,
            "y": lat,
            "radius": radius,
            "size": min(max(size, 1), 15),
            "sort": "distance",
        }
        resp = await self._request(
            "GET", "/v2/local/search/category.json", params=params
        )
        return resp.get("documents", [])

    # -------------------- Keyword fallback (e.g. "스타벅스") --------------------
    @retry(
        reraise=True,
        retry=retry_if_exception_type(httpx.TransportError),
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=0.3, min=0.3, max=2),
    )
    async def search_keyword(
        self,
        keyword: str,
        lng: float,
        lat: float,
        radius: int,
        size: int = 15,
    ) -> list[dict[str, Any]]:
        """Keyword search (used for things like Starbucks where category alone is too broad)."""
        radius = max(0, min(radius, 20000))
        params = {
            "query": keyword,
            "x": lng,
            "y": lat,
            "radius": radius,
            "size": min(max(size, 1), 15),
            "sort": "distance",
        }
        resp = await self._request(
            "GET", "/v2/local/search/keyword.json", params=params
        )
        return resp.get("documents", [])

    # -------------------- Internal --------------------
    async def _request(self, method: str, path: str, **kwargs: Any) -> dict[str, Any]:
        try:
            response = await self._client.request(method, path, **kwargs)
        except httpx.TransportError as exc:
            logger.warning("Kakao transport error on {} {}: {}", method, path, exc)
            raise

        if response.status_code == 429:
            raise RateLimitedByUpstreamError(
                "Kakao API rate limit exceeded",
                detail={"path": path},
            )
        if response.status_code >= 400:
            try:
                body = response.json()
            except Exception:
                body = {"text": response.text}
            logger.error(
                "Kakao API error {} on {} — {}", response.status_code, path, body
            )
            raise ExternalAPIError(
                f"Kakao API error: HTTP {response.status_code}",
                detail={"status": response.status_code, "body": body, "path": path},
            )
        return response.json()


# ---- Singleton accessor ----
_kakao_singleton: KakaoClient | None = None


def get_kakao_client() -> KakaoClient:
    """FastAPI dependency. Returns the shared client instance."""
    global _kakao_singleton
    if _kakao_singleton is None:
        _kakao_singleton = KakaoClient()
    return _kakao_singleton
