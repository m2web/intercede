---
name: verify-intercede-stack
description: Validates both the FastAPI backend and Vite frontend build locally before committing changes.
---

# Verify Intercede Stack

Run these checks in order whenever code changes are made:

1. **Inspect Modified Paths:** Check `git status` to see whether `backend/` Python files, `frontend/` JS/HTML/CSS files, or both changed.
2. **Backend Check:**
   - Using `backend/.venv/Scripts/python.exe` (or active venv), verify Python syntax compiles cleanly:
     ```bash
     backend/.venv/Scripts/python.exe -m py_compile backend/app.py backend/news_service.py backend/prayer_service.py backend/storage_service.py
     ```
   - Run `pytest` if a test suite exists in the repository.
   - Confirm `backend/app.py` imports cleanly and exposes a valid OpenAPI schema without startup errors:
     ```bash
     backend/.venv/Scripts/python.exe -c "import sys; sys.path.insert(0, 'backend'); import app; schema = app.app.openapi(); assert '/api/health' in schema['paths'] and '/api/prayers' in schema['paths']; print('OpenAPI OK:', list(schema['paths'].keys()))"
     ```
3. **Frontend Check:**
   - Run `npm run build` in `frontend/` to ensure Vite bundles cleanly into `frontend/dist/` with zero broken imports or asset paths:
     ```bash
     npm --prefix frontend run build
     ```
4. **Report:** Summarize pass/fail status and fix any linter, syntax, or build errors before concluding.
