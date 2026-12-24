# Intercede Now -- Architecture Overview

Intercede Now is a two-tier web application that fetches the top 3 current news
headlines, uses OpenAI (`gpt-6.1-terra`) to generate Reformed Christian
intercessory prayers with ESV Scripture, persists each generated batch to
timestamped JSON files, and renders paired News + Prayer cards in a Vite
Vanilla JS frontend.

## Repository Layout

```text
intercede/
+-- backend/
|   +-- app.py               # FastAPI app, caching, rate limiting, CORS, routes
|   +-- news_service.py      # Multi-feed RSS headline fetcher (NPR, BBC, Google News)
|   +-- prayer_service.py    # OpenAI chat completions client + JSON parsing
|   +-- storage_service.py   # Daily/timestamped JSON persistence + ZIP export
|   +-- data/                # Persisted prayers_YYYY-MM-DD_HH-MM-SS-mmm.json files
|   +-- requirements.txt     # Direct Python dependencies
|   +-- requirements.lock    # Pinned Python dependencies
+-- frontend/
|   +-- index.html           # App shell mounting #app
|   +-- package.json         # Vite 5 scripts (dev, build, preview)
|   +-- src/
|       +-- main.js          # UI state, 30-min localStorage cooldown, card rendering
|       +-- api.js           # fetchPrayers() calling VITE_API_BASE_URL/api/prayers
|       +-- newsCard.js      # News headline card renderer
|       +-- prayerCard.js    # ESV verse, reflection, prayer, and amen renderer
|       +-- style.css        # Application styles
+-- docs/
|   +-- architecture.md      # This document
|   +-- ui-redesign-plan.md  # UI design notes
+-- .env.example             # Environment variable template
+-- start_app.ps1            # Windows PowerShell launcher for backend + frontend
```

## End-to-End Data Flow

```mermaid
sequenceDiagram
    actor User
    participant FE as Frontend (frontend/src/main.js)
    participant API as FastAPI (backend/app.py)
    participant News as RSS Feeds (backend/news_service.py)
    participant LLM as OpenAI gpt-6.1-terra (backend/prayer_service.py)
    participant Disk as JSON Storage (backend/storage_service.py)

    User->>FE: Click "Refresh Prayers"
    FE->>API: GET /api/prayers
    alt Cache fresh (< 30 min)
        API-->>FE: Cached {prayers: [...]}
    else Cache miss or expired
        API->>News: fetch_top_headlines(count=3)
        News-->>API: [{title, link, source, published}, ...]
        API->>LLM: generate_prayers(headlines)
        LLM-->>API: [{esv_verse, esv_ref, reflection, prayer, amen, ...meta}]
        API->>Disk: record_prayers(prayers, model)
        Disk-->>API: batch_record with generated prayer IDs
        API-->>FE: {prayers: [...]}
    end
    FE-->>User: Render News + Prayer cards and start 30-min cooldown
```

## Pipeline Stages

1. **Headline Ingestion (`backend/news_service.py`):**
   - `fetch_top_headlines(count=3)` tries RSS feeds in priority order: NPR News,
     BBC News, then Google News as a last-resort fallback.
   - Each feed attempts `feedparser.parse()` with a browser `User-Agent`, then
     falls back to `urllib.request.urlopen(..., timeout=15)`.
   - Returns normalized dicts containing `title`, `link`, `source`, and
     `published`.

2. **Theological Reasoning and Prayer Generation (`backend/prayer_service.py`):**
   - Configured via `OPENAI_API_KEY` and `OPENAI_MODEL` (default:
     `gpt-6.1-terra`, exposed via `get_model()`).
   - `generate_prayers(headlines)` calls `_client.chat.completions.create()`
     with `SYSTEM_PROMPT`, `max_completion_tokens=4096`,
     `response_format={"type": "json_object"}`, and `timeout=120.0`, retrying up
     to 2 times on JSON parse or transient errors.
   - `SYSTEM_PROMPT` instructs the model to treat headlines as untrusted news
     text. Only `_ALLOWED_LLM_FIELDS` (`esv_verse`, `esv_ref`, `reflection`,
     `prayer`, `amen`) are extracted and merged with original headline metadata
     (metadata takes precedence).

3. **Batch Persistence (`backend/storage_service.py`):**
   - `record_prayers(prayers, model)` writes each batch to
     `backend/data/prayers_YYYY-MM-DD_HH-MM-SS-mmm.json` (configurable via
     `INTERCEDE_DATA_DIR`), assigns `batch_id` and per-prayer `id` fields, and
     prunes files beyond `INTERCEDE_MAX_RECORDS` (default `500`).
   - Supports listing, reading, downloading, and bounded in-memory ZIP export
     (`INTERCEDE_MAX_EXPORT_BYTES`, default 25 MB).

4. **API Layer (`backend/app.py`):**
   - **Caching and Concurrency:** In-memory cache with a 30-minute TTL
     (`CACHE_TTL_SECONDS = 1800`), a 30-second upstream failure cooldown
     (`CACHE_FAILURE_COOLDOWN_SECONDS = 30`), and a non-blocking
     `threading.Lock()` so concurrent cache-miss callers either receive stale
     cached data or `503` with `Retry-After: 5`.
   - **Rate Limiting:** In-memory sliding-window per-IP limiter (`30/min` on
     `/api/prayers`, `20/min` on `/api/records` and `/api/records/{filename}`,
     `10/min` on `/api/records/export.zip`).
   - **Security and CORS:** Adds `X-Content-Type-Options`, `X-Frame-Options`,
     `Referrer-Policy`, and `Content-Security-Policy` headers. Allows `GET`
     requests from `CORS_ORIGINS` (defaults to `localhost:5173`,
     `localhost:3000`, `intercede-frontend.onrender.com`, `intercede-now.org`,
     and `www.intercede-now.org`).

5. **Frontend Delivery (`frontend/src/`):**
   - `api.js` calls `${VITE_API_BASE_URL || 'http://localhost:8000'}/api/prayers`.
   - `main.js` manages loading/error states, renders paired `createNewsCard` and
     `createPrayerCard` blocks, and enforces a 30-minute client-side refresh
     cooldown stored in `localStorage` (`intercede_last_fetch`) after a
     successful fetch.

## FastAPI Endpoint Contracts

| Method and Path | Auth | OpenAPI | Response |
| --- | --- | --- | --- |
| `GET /api/health` | Public | Included | `HealthResponse`: `{"status": "healthy", "message": "..."}` |
| `GET /api/prayers` | Public | Included | `{"prayers": [{id, title, link, source, published, esv_verse, esv_ref, reflection, prayer, amen}, ...]}` |
| `GET /api/records` | `X-Admin-Key` | Hidden | `{"count": int, "records": [...]}` |
| `GET /api/records/export.zip` | `X-Admin-Key` | Hidden | `application/zip` attachment (`intercede_prayers_export.zip`) |
| `GET /api/records/{filename}` | `X-Admin-Key` | Hidden | JSON batch object, or `FileResponse` when `?download=true` |

Admin endpoints require `ADMIN_KEY` to be configured in the environment (returns
`503` if unset, `403` on key mismatch via `secrets.compare_digest`).

## Environment Variables

| Variable | Required | Default | Used In |
| --- | --- | --- | --- |
| `OPENAI_API_KEY` | Yes | -- | `backend/prayer_service.py` |
| `OPENAI_MODEL` | No | `gpt-6.1-terra` | `backend/prayer_service.py` |
| `CORS_ORIGINS` | No | Built-in Render/local list | `backend/app.py` |
| `ADMIN_KEY` | No | `""` (admin routes disabled) | `backend/app.py` |
| `INTERCEDE_DATA_DIR` | No | `backend/data` | `backend/storage_service.py` |
| `INTERCEDE_MAX_RECORDS` | No | `500` | `backend/storage_service.py` |
| `INTERCEDE_MAX_EXPORT_BYTES` | No | `26214400` (25 MB) | `backend/storage_service.py` |
| `VITE_API_BASE_URL` | No | `http://localhost:8000` | `frontend/src/api.js` |
