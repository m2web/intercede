---
name: render-deploy-check
description: Audits Render startup configuration, dependency manifests, CORS origins, and frontend API routing to prevent deployment failures.
---

# Render Deployment Pre-Flight Check

Execute whenever deployment settings, dependencies, or server entry points change:

1. **Check Render Entry Point and Manifests:**
   - Note that this repository does not currently commit a `Procfile` or `render.yaml` (Render services are configured via the Render dashboard). If either file is added, verify exact casing (`Procfile`, `render.yaml`) and that uvicorn binds `0.0.0.0:$PORT` with module `app:app` from `backend/`.
   - Verify `backend/app.py` exposes `app = FastAPI(...)` cleanly.
2. **Dependency Sync:**
   - Confirm every third-party Python package imported in `backend/*.py` (`fastapi`, `uvicorn`, `openai`, `python-dotenv`, `feedparser`) is listed in `backend/requirements.txt` and pinned in `backend/requirements.lock`.
   - Confirm `frontend/package.json` lists all frontend dependencies (`vite`) and builds cleanly via `npm --prefix frontend run build`.
3. **CORS, Environment, and Frontend Routing:**
   - Verify `_DEFAULT_CORS_ORIGINS` in `backend/app.py` includes `https://intercede-frontend.onrender.com`, `https://intercede-now.org`, and `https://www.intercede-now.org`, and that `CORS_ORIGINS` override parsing still works.
   - Verify `frontend/src/api.js` reads `import.meta.env.VITE_API_BASE_URL` with `http://localhost:8000` local fallback.
   - Verify `.env.example` documents `OPENAI_API_KEY` and `OPENAI_MODEL` (default `gpt-6.1-terra`).
