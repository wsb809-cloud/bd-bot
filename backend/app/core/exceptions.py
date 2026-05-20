"""
Domain-specific exception hierarchy.

We deliberately do NOT raise HTTPException inside the service layer.
Services raise these typed errors; the FastAPI exception handler in
`app.main` translates them into appropriate HTTP responses. This keeps
the service layer framework-agnostic.
"""

from __future__ import annotations


class AppError(Exception):
    """Base for all domain errors."""

    code: str = "app_error"
    status_code: int = 500

    def __init__(self, message: str | None = None, *, detail: dict | None = None):
        super().__init__(message or self.__class__.__name__)
        self.message = message or self.__class__.__name__
        self.detail = detail or {}


class AddressNotFoundError(AppError):
    code = "address_not_found"
    status_code = 404


class GeocodingError(AppError):
    code = "geocoding_error"
    status_code = 502


class ExternalAPIError(AppError):
    """Generic upstream (Kakao etc.) failure."""

    code = "external_api_error"
    status_code = 502


class RateLimitedByUpstreamError(AppError):
    code = "upstream_rate_limited"
    status_code = 429


class ConfigurationError(AppError):
    code = "configuration_error"
    status_code = 500
