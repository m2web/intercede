"""
app.py — FastAPI backend for Intercede.
Fetches top news headlines and generates Reformed Christian intercessory prayers.
"""

from collections import OrderedDict, deque
import logging
import os
import secrets
import threading
import time

from fastapi import FastAPI, HTTPException, Header, Request, Response
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv

import news_service
import prayer_service
import storage_service

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Admin secret key for private admin endpoints (required to access /api/records*)
ADMIN_KEY = os.getenv("ADMIN_KEY", "")


def _verify_admin_access(x_admin_key: str | None):
    expected_key = os.getenv("ADMIN_KEY", "").strip()
    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="Admin endpoints are disabled: ADMIN_KEY is not configured.",
        )
    provided = (x_admin_key or "").strip()
    if not secrets.compare_digest(provided.encode("utf-8"), expected_key.encode("utf-8")):
        raise HTTPException(status_code=403, detail="Forbidden: Invalid admin credentials.")

# ── In-memory prayer cache (30-minute TTL) ─────────────────
CACHE_TTL_SECONDS = 30 * 60  # 30 minutes
CACHE_FAILURE_COOLDOWN_SECONDS = 30  # Cooldown after upstream refresh failure
_prayer_cache: dict | None = None
_cache_timestamp: float = 0.0
_last_failure_timestamp: float = 0.0
_last_failure_status: int = 503
_last_failure_detail: str = "Unable to generate prayers right now. Please try again later."
_cache_lock = threading.Lock()

# ── Simple in-memory sliding-window rate limiter ───────────
_RATE_LIMIT_MAX_BUCKETS = 10_000
_RATE_LIMIT_SWEEP_INTERVAL = 60.0
_rate_limit_lock = threading.Lock()
_rate_limit_hits: OrderedDict[tuple[str, str], tuple[deque[float], int]] = OrderedDict()
_rate_limit_last_sweep: float = 0.0


def _get_client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _sweep_rate_limit_buckets(now: float) -> None:
    expired_keys = [
        k
        for k, (hits, win) in _rate_limit_hits.items()
        if not hits or hits[-1] < now - win
    ]
    for k in expired_keys:
        del _rate_limit_hits[k]


def _enforce_rate_limit(request: Request, bucket: str, max_requests: int, window_seconds: int = 60):
    global _rate_limit_last_sweep
    now = time.monotonic()
    key = (_get_client_ip(request), bucket)
    with _rate_limit_lock:
        if now - _rate_limit_last_sweep >= _RATE_LIMIT_SWEEP_INTERVAL or len(_rate_limit_hits) >= _RATE_LIMIT_MAX_BUCKETS:
            _sweep_rate_limit_buckets(now)
            _rate_limit_last_sweep = now

        entry = _rate_limit_hits.get(key)
        if entry is None:
            while len(_rate_limit_hits) >= _RATE_LIMIT_MAX_BUCKETS:
                _rate_limit_hits.popitem(last=False)
            hits: deque[float] = deque()
            _rate_limit_hits[key] = (hits, window_seconds)
        else:
            hits, _ = entry
            _rate_limit_hits[key] = (hits, window_seconds)
            _rate_limit_hits.move_to_end(key)

        cutoff = now - window_seconds
        while hits and hits[0] < cutoff:
            hits.popleft()
        if len(hits) >= max_requests:
            raise HTTPException(
                status_code=429,
                detail="Too many requests. Please try again later.",
            )
        hits.append(now)

app = FastAPI(
    title="Intercede API",
    description="Generates Reformed Christian intercessory prayers from today's top news headlines.",
    version="1.0.0",
)

_DEFAULT_CORS_ORIGINS = [
    "http://localhost:5173",
    "http://localhost:3000",
    "https://intercede-frontend.onrender.com",  # Render frontend
    "https://intercede-now.org",                # Custom domain
    "https://www.intercede-now.org",            # Custom domain (www)
]
_cors_origins_env = os.getenv("CORS_ORIGINS", "").strip()
CORS_ORIGINS = (
    [o.strip() for o in _cors_origins_env.split(",") if o.strip()]
    if _cors_origins_env
    else _DEFAULT_CORS_ORIGINS
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Content-Type", "X-Admin-Key"],
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    if request.url.path in ("/docs", "/docs/oauth2-redirect", "/redoc"):
        response.headers.setdefault("Content-Security-Policy", "frame-ancestors 'none'")
    else:
        response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
    return response


class HealthResponse(BaseModel):
    status: str
    message: str


@app.get("/api/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint."""
    return HealthResponse(status="healthy", message="Intercede API is running")


@app.get("/api/prayers")
def get_prayers(request: Request):
    """
    Fetch top 3 news headlines and generate an intercessory prayer for each.

    Returns cached data if available and less than 30 minutes old.
    Otherwise fetches fresh headlines, generates prayers via the LLM,
    caches the result, and returns it.

    Returns a list of objects each containing:
      title, link, source, published, esv_verse, reflection, prayer
    """
    global _prayer_cache, _cache_timestamp
    global _last_failure_timestamp, _last_failure_status, _last_failure_detail

    _enforce_rate_limit(request, bucket="prayers", max_requests=30, window_seconds=60)

    # Fast path: serve from cache if still fresh
    now = time.time()
    age = now - _cache_timestamp
    if _prayer_cache is not None and age < CACHE_TTL_SECONDS:
        remaining = int(CACHE_TTL_SECONDS - age)
        logger.info("Serving cached prayers (%d s remaining)", remaining)
        return _prayer_cache

    # Fast path: fail fast during upstream failure cooldown
    if now - _last_failure_timestamp < CACHE_FAILURE_COOLDOWN_SECONDS:
        raise HTTPException(status_code=_last_failure_status, detail=_last_failure_detail)

    # Non-blocking lock acquisition prevents concurrent cache-miss callers from
    # blocking worker threads while an upstream refresh is already in progress.
    if not _cache_lock.acquire(blocking=False):
        if _prayer_cache is not None:
            logger.info("Serving stale cached prayers while refresh is in progress")
            return _prayer_cache
        raise HTTPException(
            status_code=503,
            detail="Prayers are currently being generated. Please try again shortly.",
            headers={"Retry-After": "5"},
        )

    try:
        now = time.time()
        age = now - _cache_timestamp
        if _prayer_cache is not None and age < CACHE_TTL_SECONDS:
            remaining = int(CACHE_TTL_SECONDS - age)
            logger.info("Serving cached prayers (%d s remaining)", remaining)
            return _prayer_cache

        if now - _last_failure_timestamp < CACHE_FAILURE_COOLDOWN_SECONDS:
            raise HTTPException(status_code=_last_failure_status, detail=_last_failure_detail)

        # Cache miss or expired — fetch fresh data
        try:
            headlines = news_service.fetch_top_headlines(count=3)
            if not headlines:
                logger.error("news_service returned 0 headlines — returning 503")
                raise HTTPException(status_code=503, detail="Could not fetch news headlines.")
            logger.info("Fetched %d headlines, generating prayers…", len(headlines))
            prayers = prayer_service.generate_prayers(headlines)

            # Automatically record generated prayers to daily JSON file on disk
            batch = storage_service.record_prayers(prayers, model=prayer_service.get_model())
            recorded_prayers = batch.get("prayers", prayers)
            response = {"prayers": recorded_prayers}

            # Store in cache and clear any prior failure cooldown
            _prayer_cache = response
            _cache_timestamp = time.time()
            _last_failure_timestamp = 0.0
            logger.info("Prayers cached for %d seconds", CACHE_TTL_SECONDS)

            return response
        except HTTPException as exc:
            _last_failure_timestamp = time.time()
            _last_failure_status = exc.status_code
            _last_failure_detail = str(exc.detail)
            raise
        except Exception:
            logger.exception("Unhandled error in get_prayers")
            _last_failure_timestamp = time.time()
            _last_failure_status = 500
            _last_failure_detail = "Unable to generate prayers right now. Please try again later."
            raise HTTPException(
                status_code=_last_failure_status,
                detail=_last_failure_detail,
            )
    finally:
        _cache_lock.release()


@app.get("/api/records", include_in_schema=False)
def get_recorded_batches(
    request: Request,
    x_admin_key: str | None = Header(None),
):
    """
    Private endpoint: List all recorded prayer JSON batches stored on the server.
    """
    _enforce_rate_limit(request, bucket="admin", max_requests=20, window_seconds=60)
    _verify_admin_access(x_admin_key)
    records = storage_service.list_records()
    return {
        "count": len(records),
        "records": records,
    }


@app.get("/api/records/export.zip", include_in_schema=False)
def export_all_records_zip(
    request: Request,
    x_admin_key: str | None = Header(None),
):
    """
    Private endpoint: Download all recorded prayer JSON files as a single ZIP archive.
    """
    _enforce_rate_limit(request, bucket="admin", max_requests=10, window_seconds=60)
    _verify_admin_access(x_admin_key)
    zip_bytes = storage_service.create_zip_archive()
    if not zip_bytes:
        raise HTTPException(status_code=404, detail="No recorded prayer files found to export.")

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={
            "Content-Disposition": "attachment; filename=intercede_prayers_export.zip"
        },
    )


@app.get("/api/records/{filename}", include_in_schema=False)
def get_single_record(
    filename: str,
    request: Request,
    download: bool = False,
    x_admin_key: str | None = Header(None),
):
    """
    Private endpoint: View or download a specific recorded JSON file by its filename.
    """
    _enforce_rate_limit(request, bucket="admin", max_requests=20, window_seconds=60)
    _verify_admin_access(x_admin_key)
    record_path = storage_service.get_record_path(filename)
    if not record_path:
        raise HTTPException(status_code=404, detail=f"Record file '{filename}' not found.")

    if download:
        return FileResponse(
            record_path,
            media_type="application/json",
            filename=os.path.basename(record_path),
        )

    data = storage_service.get_record(filename)
    if data is None:
        raise HTTPException(status_code=404, detail=f"Could not read record file '{filename}'.")
    return data


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
