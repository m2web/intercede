---
trigger: always_on
description: Enforces FastAPI backend and Vite Vanilla JS frontend conventions across m2web/intercede.
---

# Stack and Architectural Boundaries

1. **Frontend Simplicity:** Keep `frontend/` in **Vite + Vanilla JavaScript**. Do not introduce React, Vue, Tailwind, or heavy UI frameworks unless explicitly requested.
2. **Backend Discipline:** Use **FastAPI** in `backend/app.py` with Pydantic models (like `HealthResponse`) for new or refactored request and response schemas, and keep service logic modularized in `backend/news_service.py`, `backend/prayer_service.py`, and `backend/storage_service.py`.
3. **Environment and Secrets:** Never hardcode `OPENAI_API_KEY`, `ADMIN_KEY`, or private URLs. Read configuration from environment variables (`os.getenv` in Python, `import.meta.env.VITE_API_BASE_URL` in `frontend/src/api.js`) and keep `.env.example` updated whenever a new variable is added.
4. **Error Handling on External Calls:** Both RSS headline fetching (`backend/news_service.py`, 15s urllib timeout and multi-feed fallback) and OpenAI API calls (`backend/prayer_service.py`, 120s timeout and retry loop) must have explicit timeouts and graceful error handling so upstream failures do not crash the FastAPI worker.
