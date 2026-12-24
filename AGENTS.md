# Intercede Now -- Agent Harness

AI-powered prayer companion: fetches top news headlines from RSS feeds,
performs theological reasoning, and generates Reformed Christian intercessory
prayers with ESV Scripture.

## Architecture and Commands

- **Backend:** Python / FastAPI (`backend/app.py`, `gpt-6.1-terra` via OpenAI SDK)
- **Frontend:** Vite + Vanilla JavaScript (`frontend/`)
- **Hosting:** Render (`intercede-now.org` frontend, Render web service for backend)
- **Run Both Locally (Windows):** `.\start_app.ps1`
- **Run Backend Locally:** `cd backend && .\.venv\Scripts\Activate.ps1 && uvicorn app:app --reload --port 8000`
- **Run Frontend Locally:** `cd frontend && npm run dev` (build check: `cd frontend && npm run build`)

## Context Routing

- **Always follow** `.agents/rules/stack-and-boundaries.md` when editing Python or JavaScript files.
- **When editing LLM prompts, OpenAI client calls, or news-to-prayer logic**, read `.agents/rules/openai-and-prompts.md` and `docs/architecture.md`.
- **When writing or editing Markdown files**, follow `.agent/skills/markdownlint-conventions/SKILL.md`.
- **Before finishing any feature or bugfix**, run the `verify-intercede-stack` skill (`.agents/skills/verify-intercede-stack/SKILL.md`).
- **When modifying `backend/requirements.txt`, `backend/requirements.lock`, `frontend/package.json`, `backend/app.py` CORS/startup config, or environment variables**, run the `render-deploy-check` skill (`.agents/skills/render-deploy-check/SKILL.md`).
