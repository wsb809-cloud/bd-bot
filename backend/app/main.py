"""
FastAPI application entry point.

Responsibilities here are intentionally limited:
- Wire core middlewares (CORS, rate limit)
- Register routers
- Translate domain exceptions into HTTP responses
- Initialize logging
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import ORJSONResponse
from loguru import logger
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.core.logging import configure_logging

settings = get_settings()

# Rate limiter (per-IP). Used via dependency on individual routes.
limiter = Limiter(
    key_func=get_remote_address,
    default_limits=[f"{settings.RATE_LIMIT_PER_MIN}/minute"],
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    configure_logging()
    logger.info("Starting {} ({} env)", settings.APP_NAME, settings.APP_ENV)
    if not settings.KAKAO_REST_API_KEY:
        logger.warning(
            "KAKAO_REST_API_KEY is not set — geocoding & POI calls will fail."
        )
    yield
    logger.info("Shutting down {}", settings.APP_NAME)


app = FastAPI(
    title="Location Score API",
    version="0.1.0",
    default_response_class=ORJSONResponse,
    lifespan=lifespan,
)

# Middlewares
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiter wiring
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


# Domain exception → HTTP translator. Keeps service layer framework-free.
@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError):  # noqa: ARG001
    logger.warning("AppError [{}]: {}", exc.code, exc.message)
    return ORJSONResponse(
        status_code=exc.status_code,
        content={
            "error": {
                "code": exc.code,
                "message": exc.message,
                "detail": exc.detail,
            }
        },
    )


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):  # noqa: ARG001
    logger.exception("Unhandled exception")
    return ORJSONResponse(
        status_code=500,
        content={
            "error": {
                "code": "internal_server_error",
                "message": "An unexpected error occurred.",
            }
        },
    )


# Routers
app.include_router(api_router, prefix="/api/v1")


@app.get("/", tags=["meta"])
async def root():
    return {"name": settings.APP_NAME, "env": settings.APP_ENV, "version": "0.1.0"}
