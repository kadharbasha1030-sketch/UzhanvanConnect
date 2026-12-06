"""FastAPI application entry point for UzhavanConnect."""
from __future__ import annotations

from contextlib import asynccontextmanager
import logging
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import config
from .demo_store import ensure_demo_seeded
from .routes import admin_routes, auth_routes, consumer_routes, delivery_routes, demo_routes, farmer_routes, payment_routes, shared_routes
from .seed import seed_database

logger = logging.getLogger("uzhavanconnect")


def is_ephemeral_cloud_run_sqlite(
    db_path: Path, base_dir: Path, k_service: str | None = None
) -> bool:
    """Return True when Cloud Run (K_SERVICE) is configured with a non-persistent local SQLite path."""
    service = (k_service if k_service is not None else os.getenv("K_SERVICE", "")).strip()
    if not service:
        return False
    raw = str(db_path).replace("\\", "/")
    if raw.startswith(("/data/", "/mnt/")):
        return False
    try:
        return not db_path.is_absolute() or db_path.resolve().is_relative_to(base_dir.resolve())
    except Exception:
        return True


@asynccontextmanager
async def lifespan(_app: FastAPI):
    config.validate_production_settings(
        config.APP_ENV,
        config._raw_secret_key,
        config._raw_payout_key,
        config.ALLOWED_ORIGINS,
        has_razorpay=config.HAS_RAZORPAY,
        razorpay_webhook_secret=config.RAZORPAY_WEBHOOK_SECRET,
        razorpay_key_id=config.RAZORPAY_KEY_ID,
        payment_test_mode_only=config.PAYMENT_TEST_MODE_ONLY,
    )
    if is_ephemeral_cloud_run_sqlite(config.DB_PATH, config.BASE_DIR):
        logger.warning(
            "Running on Cloud Run (%s) with ephemeral local SQLite DB at %s. "
            "Mount a persistent volume (e.g. /data) with max-instances=1 and set UZHAVAN_DB_PATH and UZHAVAN_UPLOAD_DIR.",
            os.getenv("K_SERVICE", ""),
            config.DB_PATH,
        )
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    seed_database(force=False)
    ensure_demo_seeded()
    yield


_is_prod = config.APP_ENV == "production"

app = FastAPI(
    title="UzhavanConnect — AI-Powered Voice-First Farmer-to-Consumer Marketplace",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None if _is_prod else "/docs",
    redoc_url=None if _is_prod else "/redoc",
    openapi_url=None if _is_prod else "/openapi.json",
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    response.headers.setdefault("Permissions-Policy", "microphone=(self), geolocation=(self)")
    path = request.url.path
    if path.startswith(("/static/images/", "/static/audio/")):
        response.headers.setdefault("Cache-Control", "public, max-age=2592000, immutable")
    elif path.startswith(("/static/js/", "/static/css/")):
        response.headers.setdefault("Cache-Control", "public, max-age=300, must-revalidate")
    elif path in ("/", "/index.html", "/sw.js", "/manifest.webmanifest"):
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


app.add_middleware(GZipMiddleware, minimum_size=500)
app.add_middleware(
    CORSMiddleware,
    allow_origins=config.ALLOWED_ORIGINS if config.ALLOWED_ORIGINS else ["*"],
    allow_credentials=bool(config.ALLOWED_ORIGINS),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_routes.router)
app.include_router(farmer_routes.router)
app.include_router(consumer_routes.router)
app.include_router(delivery_routes.router)
app.include_router(payment_routes.router)
app.include_router(admin_routes.router)
app.include_router(shared_routes.router)
app.include_router(demo_routes.router)

config.STATIC_DIR.mkdir(parents=True, exist_ok=True)
config.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=str(config.STATIC_DIR)), name="static")
app.mount("/uploads", StaticFiles(directory=str(config.UPLOAD_DIR)), name="uploads")

FRONTEND_DIR = config.STATIC_DIR.parent
FRONTEND_INDEX = FRONTEND_DIR / "index.html"


@app.get("/manifest.webmanifest")
def serve_manifest():
    return FileResponse(
        str(FRONTEND_DIR / "manifest.webmanifest"),
        media_type="application/manifest+json",
    )


@app.get("/sw.js")
def serve_service_worker():
    return FileResponse(
        str(FRONTEND_DIR / "sw.js"),
        media_type="application/javascript",
    )


@app.get("/")
def serve_spa():
    return FileResponse(str(FRONTEND_INDEX))
