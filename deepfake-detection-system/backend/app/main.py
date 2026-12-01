"""
DeepShield-VERITAS FastAPI Application Entrypoint (`app/main.py`).

Configures:
- Structured logging
- CORS middleware (driven by `CORS_ORIGINS` env var)
- Automatic SQLite database initialization on startup
- Consistent JSON error responses (400, 413, 415, 422, 404, 500)
- Root and `/api/v1` endpoints for `/health`, `/predict/{mediaType}`, `/predict`,
  `/history`, `/analysis/*`, and `/incidents`
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.database import init_db
from app.detectors import get_detector_status
from app.routers import analysis, incidents, predict
from app.schemas import HistoryListResponse

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("deepshield")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description=(
            "Unified VERITAS + DeepShield Multimodal Deepfake Detection & Digital Media Forensics API. "
            "Exposes synchronous Stage 2 `/predict/{image|video|audio}` endpoints with Grad-CAM & STFT "
            "spectrogram XAI overlays, asynchronous job history, PDF forensic reports, and incident registry."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    # Configure CORS for Next.js frontend integration
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.on_event("startup")
    def _on_startup() -> None:
        settings.SHARED_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
        init_db()
        logger.info(
            "%s started (db=%s, detector=%s, storage=%s)",
            settings.APP_NAME,
            settings.SQLITE_DB_PATH,
            settings.DETECTOR_BACKEND,
            settings.SHARED_STORAGE_DIR,
        )

    # Consistent JSON error handlers
    @app.exception_handler(HTTPException)
    async def http_exception_handler(
        request: Request, exc: HTTPException
    ) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "status": "error",
                "statusCode": exc.status_code,
                "detail": exc.detail,
                "path": request.url.path,
            },
            headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "status": "error",
                "statusCode": 422,
                "detail": "Request validation failed.",
                "errors": exc.errors(),
                "path": request.url.path,
            },
        )

    # Mount root routers (used directly by VERITAS frontend: /predict/*, /incidents, /analysis/*)
    app.include_router(predict.router)
    app.include_router(incidents.router)
    app.include_router(analysis.router)

    # Also mount under /api/v1 for versioned API compatibility
    app.include_router(predict.router, prefix=settings.API_V1_PREFIX)
    app.include_router(incidents.router, prefix=settings.API_V1_PREFIX)
    app.include_router(analysis.router, prefix=settings.API_V1_PREFIX)

    @app.get(
        "/history",
        response_model=HistoryListResponse,
        tags=["Analysis, History & Reports"],
        summary="List analysis job history (root convenience alias)",
    )
    def root_history(
        limit: int = Query(default=20, ge=1, le=100),
        offset: int = Query(default=0, ge=0),
    ) -> Dict[str, Any]:
        return analysis.get_analysis_history(limit=limit, offset=offset)

    @app.get(
        "/health",
        tags=["System"],
        summary="Health check endpoint (polled by VERITAS frontend ModeSwitcher)",
    )
    def health_root() -> Dict[str, Any]:
        det_info = get_detector_status()
        return {
            "status": "ok",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            **det_info,
        }

    @app.get(
        f"{settings.API_V1_PREFIX}/health",
        tags=["System"],
        summary="Versioned health check endpoint",
    )
    def health_v1() -> Dict[str, Any]:
        return health_root()

    return app


app = create_app()
