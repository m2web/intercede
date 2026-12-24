# Intercede Now

> *"I urge that supplications, prayers, intercessions, and thanksgivings*
> *be made for all people...\" -- 1 Timothy 2:1 (ESV)*

An AI-powered prayer companion that fetches the top 3 news headlines,
reasons over them theologically, and generates Reformed Christian intercessory
prayers complete with relevant ESV Scripture.

## Flow Diagram

```mermaid
sequenceDiagram
    actor User
    participant FE as Frontend<br/>(Vite - localhost:5173)
    participant BE as Backend<br/>(FastAPI - localhost:8000)
    participant RSS as Google News<br/>RSS Feed
    participant AI as OpenAI<br/>gpt-6.1-terra

    User->>FE: Click "Generate Prayers"
    FE->>BE: GET /api/prayers
    BE->>RSS: Fetch Top Stories RSS
    RSS-->>BE: XML feed (top 3 headlines)
    BE->>AI: System prompt + headlines (JSON mode)
    Note over AI: Generates ESV verse,<br/>reflection & prayer<br/>per headline
    AI-->>BE: JSON {prayers: [...]}
    BE-->>FE: {prayers: [{title, link, source,<br/>published, esv_verse,<br/>reflection, prayer}, ...]}
    FE-->>User: Render News + Prayer cards
```

## Architecture

```text
intercede/
+-- backend/              # Python FastAPI
|   +-- .venv/            # Python virtual environment
|   +-- app.py            # API routes + CORS config
|   +-- news_service.py   # Multi-feed RSS -> top 3 headlines
|   +-- prayer_service.py # OpenAI -> Reformed prayers
|   +-- storage_service.py # Timestamped JSON persistence + ZIP export
|   +-- requirements.txt
|   +-- requirements.lock # Pinned backend dependencies
+-- docs/
|   +-- architecture.md   # Pipeline, endpoint contracts, and env vars
+-- evals/                # Promptfoo eval suite (JSON, theology, injection)
+-- frontend/             # Vite (vanilla JS)
|   +-- dist/             # Production build output
|   +-- public/           # Static assets
|   +-- index.html
|   +-- package.json
|   +-- src/
|       +-- main.js
|       +-- api.js
|       +-- newsCard.js
|       +-- prayerCard.js
|       +-- style.css
+-- start_app.ps1         # Launch both services (PowerShell)
+-- .env.example          # Environment variable template
```

## Quick Start

The easiest way to run both services at once:

```bash
.\start_app.ps1
```

This opens two titled terminal windows:

- **Intercede - Backend** at `http://localhost:8000`
- **Intercede - Frontend** at `http://localhost:5173`

## Manual Setup

### Step 1 - Add your OpenAI key

```bash
cp .env.example .env
# Then edit .env and add your OPENAI_API_KEY
```

**.env variables:**

| Variable         | Required | Default          | Description                                |
| ---              | ---      | ---              | ---                                        |
| `OPENAI_API_KEY` | Yes      | --               | Your OpenAI API key                        |
| `OPENAI_MODEL`   | No       | `gpt-6.1-terra`  | Override the OpenAI model                  |
| `CORS_ORIGINS`   | No       | Built-in list    | Comma-separated allowed CORS origins       |

### Step 2 - Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.lock
uvicorn app:app --reload --port 8000
```

The API will be at `http://localhost:8000`.

| Endpoint           | Description                        |
| ---                | ---                                |
| `GET /api/health`  | Health check                       |
| `GET /api/prayers` | Fetch headlines + generate prayers |

**`/api/prayers` response shape:**

```json
{
  "prayers": [
    {
      "title": "Headline text",
      "link": "https://...",
      "source": "Reuters",
      "published": "Sun, 01 Mar 2026 12:00:00 GMT",
      "esv_verse": "Verse text.",
      "esv_ref": "Book Chapter:Verse",
      "reflection": "1-2 sentence theological reflection.",
      "prayer": "Gracious Father, ..."
    }
  ]
}
```

### Step 3 - Frontend

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

**Frontend environment variable (production):**

Set `VITE_API_BASE_URL` in a `frontend/.env` file to point the frontend at a
deployed backend. Defaults to `http://localhost:8000` when not set.

```bash
VITE_API_BASE_URL=https://your-backend.onrender.com
```

## Deployment

The app is deployed on [Render](https://render.com):

<!-- markdownlint-disable MD013 -->
| Service  | URL                                                                                                                                       |
| -------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| Frontend | [`https://intercede-now.org`](https://intercede-now.org) (custom domain via Cloudflare -> `https://intercede-frontend.onrender.com`)      |
| Backend  | Deployed on Render; URL not publicly listed. Configure `VITE_API_BASE_URL` instead.                                                       |
<!-- markdownlint-enable MD013 -->

The backend's CORS policy explicitly allows the custom domain (`intercede-now.org`
and `www.intercede-now.org`), the Render frontend origin, and `localhost:5173` /
`localhost:3000` for local development.

## How It Works

1. **News**: Google News Top Stories RSS is parsed for the top 3 US headlines
   (free, no API key required). Each headline includes its `title`, `link`,
   `source`, and `published` date.
2. **Reasoning**: All 3 headlines are sent to `gpt-6.1-terra` (configurable via
   `OPENAI_MODEL`) with a Reformed Christian system prompt that instructs the
   model to:
   - Open each prayer with a varied Reformed address (e.g. *"Sovereign Lord..."*,
     *"Gracious Father..."*) — unique per headline
   - Reflect in 1-2 sentences on the headline's spiritual significance
   - Write a focused 3-4 sentence intercessory petition for those affected
   - Include a relevant ESV Bible verse with its reference (`esv_verse` + `esv_ref`)
   - Close with a doxological phrase
3. **Display**: The Vite frontend renders news + prayer cards side-by-side in a
   dark glassmorphism UI. External content is rendered as plain text with
   validated headline links. After a successful fetch the Refresh button is
   locked for 30 minutes; a live countdown (`mm:ss`) is shown on the button and
   the lock is stored in `localStorage` so it survives page reloads. If the
   request fails the button re-enables immediately with no cooldown applied.
4. **Caching and Safeguards**: Generated prayers are cached server-side for
   30 minutes with non-blocking refresh coordination, rate limiting, and
   standard HTTP security headers.

For detailed pipeline diagrams, endpoint contracts, and environment variables,
see [`docs/architecture.md`](docs/architecture.md).

## Prompt Evaluations

An on-demand [Promptfoo](https://www.promptfoo.dev/) eval suite lives in
[`evals/`](evals/README.md). It loads `SYSTEM_PROMPT` directly from
`backend/prayer_service.py` and tests 3-headline batches for JSON schema
compliance, topic-specific ESV Scripture alignment, Reformed tone, and
prompt-injection resilience.

```bash
promptfoo eval -c evals/promptfooconfig.yaml --env-file .env
promptfoo view
```
