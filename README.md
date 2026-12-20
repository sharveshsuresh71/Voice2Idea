# Voice Into Idea AI — Hackathon Edition

**Your voice. Your idea. Your next discovery.**

Voice Into Idea AI helps students turn a rough spoken or typed idea into a structured, feasibility-checked STEM project. The student records an idea, gets a project blueprint, saves it, and later returns to continue with an AI mentor that remembers the project.

---

## Features

- **Voice-to-idea studio:** browser speech recognition, an editable transcript, and text input as an alternative.
- **AI project architect:** generates a validated blueprint: problem, solution, STEM categories, difficulty, materials, methodology, experiments, timeline, budget estimate, expected outcomes, feasibility notes and safety notes.
- **Saved projects:** create, view, change status, tick milestones and delete. Each student only ever sees their own projects.
- **AI STEM mentor:** gives hints and questions rather than answers, adjusted to the student's level. Can be tied to one of the student's projects.
- **Persistent semantic memory:** project saves and progress changes are stored as memory facts with embeddings (pgvector). Idea generation and mentor replies retrieve the most relevant memories for that student only.
- **Resilient AI:** Gemini is primary and Groq is an automatic fallback. Timeouts, retries with backoff on rate limits and server errors, and clean error messages when all providers are unavailable.

Not yet included: PDF/Markdown export, STEM discovery recommendations, Google sign-in, object storage for uploads, and a server-side Whisper fallback. See [Known limitations](#known-limitations).

---

## Architecture

```
 Browser (React + Vite + TypeScript)         Vercel
        │  HTTPS, JSON, Bearer JWT
        ▼
 FastAPI backend (Docker)                    Render
   ├── auth        register / login / me     bcrypt + JWT
   ├── ideas       generate blueprint        Gemini → Groq fallback
   ├── projects    CRUD, owner-scoped
   ├── mentor      chat with memory context
   └── memory      pgvector semantic search, owner-scoped
        │  SQLAlchemy + psycopg (pooled)
        ▼
 Neon PostgreSQL + pgvector
   users · projects · memory_facts · memory_embeddings
```

- **Migrations** run automatically at container start with Alembic (`alembic upgrade head`) before the API starts.
- **Isolation** is enforced in the API: every project and memory query filters by the authenticated user's ID, and another student's ID returns `404`. Memory embeddings also carry an `owner_id` that is checked on every search.
- **Local development** can use SQLite for quick runs. Production and the full test suite use PostgreSQL with pgvector.

---

## Folder structure

```
voice-into-idea-ai/
├── README.md
├── render.yaml                       Render Blueprint (backend service)
├── .gitignore
├── backend/
│   ├── Dockerfile                    runs migrations, then uvicorn
│   ├── .dockerignore
│   ├── .env.example                  template only; copy to .env
│   ├── alembic.ini
│   ├── requirements.txt
│   ├── migrations/
│   │   ├── env.py                    reads DATABASE_URL from settings
│   │   ├── script.py.mako
│   │   └── versions/
│   │       ├── 0001_core_tables.py
│   │       └── 0002_pgvector_memory_embeddings.py
│   ├── app/
│   │   ├── main.py                   FastAPI app, CORS, /health
│   │   ├── config.py                 settings from environment
│   │   ├── database.py               engine and session
│   │   ├── auth/                     password hashing, JWT, register/login routes
│   │   ├── api/routes.py             ideas, projects, mentor, memory endpoints
│   │   ├── ai/
│   │   │   ├── provider.py           Gemini/Groq, retries, timeouts, embeddings
│   │   │   └── architect.py          blueprint and mentor prompts
│   │   ├── memory/service.py         remember / semantic search / recent facts
│   │   ├── models/entities.py        SQLAlchemy models
│   │   └── schemas/projects.py       Pydantic request/response schemas
│   └── tests/
│       ├── conftest.py               test database setup via Alembic, fake embeddings
│       ├── test_api.py               auth, projects, mentor, retries, failures
│       ├── test_memory.py            semantic ranking and owner isolation
│       ├── test_migrations.py        models match migrations; reversible
│       └── test_providers.py         provider timeouts, fallback, payload checks
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── vercel.json                   SPA routing on Vercel
    ├── .env.example
    ├── index.html
    └── src/
        ├── main.tsx · App.tsx · styles.css
        ├── components/Layout.tsx     app shell and route guard
        ├── hooks/useAuth.tsx · useSpeech.ts
        ├── pages/                    AuthPage, StudioPage, ProjectsPages, MentorPage
        ├── services/api.ts           typed API client
        ├── types/index.ts
        └── __tests__/                Vitest + Testing Library suites
```

---

## Local setup (Windows, PowerShell)

Prerequisites: Python 3.12 or newer, Node.js 20 or newer, and a Neon database (see below) or local PostgreSQL 16 with the `pgvector` extension.

### 1. Backend

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env
# Edit .env: set DATABASE_URL, JWT_SECRET and your AI keys (see "Gemini and Groq" below).

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

Check it: open <http://localhost:8000/health>. It should return `{"status":"ok","database":true}`.

Quick local run without Neon: set `DATABASE_URL=sqlite:///./dev.db` in `.env`. SQLite is for development only; semantic search falls back to a Python implementation there and migrations still apply.

### 2. Frontend

Open a second PowerShell window:

```powershell
cd frontend
npm install
Copy-Item .env.example .env.local
# .env.local contains VITE_API_URL=http://localhost:8000
npm run dev
```

Open <http://localhost:5173>, create an account, and try Voice Studio. Browser voice input works in Chrome and Edge; other browsers show a message and the student can type the idea.

### 3. Tests

Backend, on SQLite (fast):

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
pytest -q
```

Backend, on PostgreSQL with pgvector (recommended, matches production):

```powershell
$env:DATABASE_URL = "postgresql+psycopg://USER:PASSWORD@localhost:5432/via_test"
pytest -q
```

Frontend:

```powershell
cd frontend
npm test              # Vitest suites
npm run build         # type check + production bundle
```

---

## Neon database setup

1. Create a project at <https://neon.tech>. Neon enables `pgvector` on request; the migration runs `CREATE EXTENSION IF NOT EXISTS vector`, so the database user needs permission to create extensions (the default project owner has it).
2. In the Neon console, copy the **pooled** connection string.
3. Change the scheme from `postgresql://` to `postgresql+psycopg://` and keep `sslmode=require`:

   ```
   postgresql+psycopg://USER:PASSWORD@ep-xxxx-pooler.REGION.aws.neon.tech/neondb?sslmode=require
   ```

4. Put it in `backend/.env` locally and in Render as `DATABASE_URL`. Never commit it.
5. Run `alembic upgrade head` once locally to create the tables, or let the deployed container do it on start.

---

## Gemini and Groq configuration

Get keys from Google AI Studio (Gemini) and the Groq console.

| Variable | Purpose |
| --- | --- |
| `AI_PROVIDER` | `gemini` (default) or `groq`. The other becomes the fallback. |
| `GEMINI_API_KEY` | Required for Gemini generation, mentor replies and embeddings. |
| `GEMINI_MODEL` | Default `gemini-2.0-flash`. |
| `GEMINI_EMBEDDING_MODEL` | Default `text-embedding-004` (768 dimensions, matches the database column). |
| `GROQ_API_KEY` | Fallback provider for generation and mentor replies. |
| `GROQ_MODEL` | Default `llama-3.3-70b-versatile`. |
| `AI_TIMEOUT_SECONDS` | Per-request timeout, default 30. |
| `AI_MAX_RETRIES` | Retries on 429 and 5xx responses before failing over, default 2. |

Behaviour: if the primary provider times out, is rate limited or returns an error that will not succeed on retry, the request moves to the fallback. If every provider fails, the API returns `503` and the UI shows a friendly message. If the model returns output that does not match the project schema, the API returns `502` and the student can try again.

Embeddings are optional. Without `GEMINI_API_KEY`, memory saving still works, and retrieval falls back to the most recent memories.

---

## Deployment

### Backend on Render

1. Push this repository to GitHub.
2. In Render, choose **New → Blueprint** and select the repository. Render reads `render.yaml`.
3. When prompted, set these secrets in the Render dashboard (they are marked `sync: false`):
   - `DATABASE_URL`: the Neon pooled URL.
   - `CORS_ORIGINS`: your Vercel URL, for example `https://voice-into-idea-ai.vercel.app`. Use commas for several origins. Do not use `*`.
   - `GEMINI_API_KEY` and `GROQ_API_KEY`.
4. `JWT_SECRET` is generated by Render. Keep it private.
5. Deploy. The Docker container runs `alembic upgrade head`, then starts uvicorn on `$PORT`.
6. Check `https://YOUR-SERVICE.onrender.com/health`.

Health checks use `/health`. The endpoint returns 200 whenever the process is running and reports database status in the body, so a short database interruption does not restart the service.

### Frontend on Vercel

1. In Vercel, choose **Add New → Project** and import the repository.
2. Set **Root Directory** to `frontend`. Framework preset: Vite. `vercel.json` already sets the build command, output directory and SPA rewrites.
3. Add the environment variable `VITE_API_URL` = your Render backend URL, for example `https://voice-into-idea-api.onrender.com`.
4. Deploy, then add the Vercel URL to `CORS_ORIGINS` on Render and redeploy the backend.

---

## Testing

| Command | What it covers |
| --- | --- |
| `pytest -q` (backend) | Auth, project isolation, mentor scoping, AI retries/timeouts/fallback, invalid AI output, semantic memory ranking and owner isolation, migration drift, migration reversibility. |
| `npm test` (frontend) | Login and register flows, wrong-password messages, voice input (mocked Web Speech API), generation and save flow, error messages, project list states, API client behaviour. |
| `npm run build` (frontend) | TypeScript strict type check and production bundle. |

The backend tests run the Alembic migrations before each test, so the schema is always built from migrations. Pointing `DATABASE_URL` at PostgreSQL runs the real pgvector similarity queries.

---

## Known limitations

- **External services are not verified in this release.** The automated tests mock Gemini and Groq. Live generation, embeddings, fallback behaviour under real quota limits, and Neon connectivity must be checked with your own keys and database before a demo.
- **Docker image build not verified in the development sandbox** (no Docker daemon was available). The Dockerfile follows standard patterns and runs the same start command used in local testing.
- **Frontend tests cover the core flows only**, not every page or mobile layout. Responsive design has been reviewed by reading CSS, not by device testing.
- **Browser voice input** depends on Web Speech API support. Chrome and Edge are the reliable targets. A server-side Whisper fallback is planned.
- **Memory** keeps structured facts and embeddings, not raw chat history. Semantic search quality depends on the embedding model.
- **No PDF/Markdown export, STEM discovery, Google sign-in, or file uploads yet.**
- **Rate limiting** is not implemented at the API level. Add it (for example at Render or with a middleware) before opening the app to many users.
- **Account deletion** is not exposed in the UI yet. The API does not provide a delete-account endpoint.
- **pgvector HNSW index** is created for cosine search. Very large memory stores should be re-checked for index settings.

---

## Security notes

- Passwords are hashed with bcrypt. JWTs are signed with `JWT_SECRET`, which must be a long random value in production.
- Tokens expire (default 7 days). The frontend stores the token in `localStorage`, which is acceptable for a hackathon MVP but should move to httpOnly cookies before real student data is handled.
- Secrets live only in `.env` (ignored by git) and the Render dashboard. The browser never receives AI keys or database credentials.
- CORS is restricted to `CORS_ORIGINS`.

---

## AI coding-assistant attribution

Parts of this repository were written with the assistance of **Claude** (Anthropic), running as **Claude Haiku 5.5** inside an AI coding session. The assistant generated code, tests and documentation in response to requirements from the project team. A human reviewed the requirements and is responsible for running the tests, reviewing the code, supplying credentials and deciding what ships.

When this repository is committed with git, commits made through the assistant carry these trailers:

```
Co-Authored-By: Claude Haiku 5.5 <noreply@anthropic.com>
```

Pull requests created through Claude Code end with: `🤖 Generated with [Claude Code](https://claude.com/claude-code)`.

Follow your event's rules on AI assistance and credit the tools you used in your own submission.

---

## Licence

No licence has been chosen yet. Add one before publishing the repository publicly.
