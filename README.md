# ARC — Adaptive Reasoning Core

ARC is an enterprise intelligence workspace for organizing source material and asking questions with inspectable evidence. Its local MVP includes workspace authentication, scoped knowledge collections, PDF/TXT/Markdown upload and extraction, hybrid passage retrieval, source inspection, and usage recording.

> **Current status:** early development MVP. The UI and API work locally with a clearly labeled development retrieval mode, chunked ingestion through an ARQ worker, optional provider answers, PostgreSQL full-text retrieval, and opt-in Gemini embeddings with pgvector. See [known limitations](#known-limitations).

## Implemented

- Email/password registration and login with Argon2 password hashing and signed bearer tokens.
- Workspace membership with owner/admin/member roles, workspace switching, and tenant-scoped API queries.
- Knowledge-base create/list, upload validation, text extraction for PDF/TXT/Markdown, and document status.
- Development retrieval over extracted document passages, grounded excerpt response, citations, and source inspection.
- Optional Gemini, Anthropic, or OpenAI-compatible answer generation through configured environment keys.
- PostgreSQL full-text retrieval and opt-in Gemini embeddings with pgvector ranking.
- Alembic migrations, including a PostgreSQL HNSW index for vector search.
- Prompt Studio API for workspace-scoped prompt drafts, immutable version history, and metered runs through the configured provider.
- ARC Eval datasets and persisted deterministic retrieval runs with Recall@K, Precision@K, and MRR.
- Workspace usage records, dashboard counters, provider-independent UI framing, and live/readiness endpoints.
- Next.js responsive workspace interface with Overview, Knowledge, AI Chat, Prompt Studio, Eval, Team, and Usage screens.
- Docker Compose configuration for PostgreSQL 16 with pgvector, Redis, LocalStack S3, backend, and frontend.

## Planned or partial

HttpOnly cookies are available with `ARC_AUTH_COOKIES=true` but local Compose defaults to bearer-token compatibility. Membership invitations currently require an existing ARC account. Eval currently reports deterministic lexical reference matching only; it does not run generation scoring or compare provider/prompt variants. Encrypted provider credentials, LangGraph agents, MCP, and extended observability are not implemented. Redis powers the ARQ ingestion queue and Compose enables Redis-backed auth limits. PostgreSQL RLS runs through a restricted runtime role. LocalStack S3 stores original uploads privately; extracted text and chunks remain in PostgreSQL. Alembic migrations run on API startup.

## Architecture

```text
frontend (Next.js, :3000) ──REST──> backend (FastAPI, :8000) ──> PostgreSQL/pgvector (:5432)
                                                              ├──> Redis (:6380 host / 6379 container)
                                                              └──> LocalStack S3 (:4566)
```

The current code is a modular monolith foundation. See [architecture](docs/architecture/overview.md), [AI gateway](docs/ai-gateway.md), [RAG](docs/rag/pipeline.md), [security](docs/security/threat-model.md), and [deployment](docs/deployment/local.md).

## Screenshots

Screenshots will be added after the first browser review. The current app can be opened locally at `http://localhost:3000`.

## Prerequisites

- Docker Desktop with the Linux engine running for Compose.
- Or Python 3.12+, Node.js 22+, and npm for direct development.

## Start with Docker

```powershell
Copy-Item .env.example .env
docker compose up --build
```

Open [http://localhost:3000](http://localhost:3000). API docs are at [http://localhost:8000/docs](http://localhost:8000/docs). Redis uses host port `6380`; services use `redis:6379` inside Compose. Compose uses local-only placeholder credentials. Set unique `JWT_SECRET` and `ARC_RUNTIME_DB_PASSWORD`, `ARC_AUTH_COOKIES=true`, `ARC_ENV=production`, and explicit `CORS_ORIGINS` before any shared deployment. For production S3, provision the bucket and set the AWS credentials and endpoint before startup.

## Direct development

Backend (from repository root):

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
$env:DATABASE_URL = "sqlite+aiosqlite:///./arc.db"
$env:JWT_SECRET = "replace-with-a-long-random-secret"
uvicorn app.main:app --reload
```

Frontend (another terminal):

```powershell
cd frontend
npm install
npm run dev
```

The local API defaults to SQLite for a lightweight development run. Compose configures PostgreSQL. Alembic migrations run at API startup; inspect the current revision with `docker compose exec backend alembic current`.

## API

The versioned API currently exposes `/api/v1/auth/register`, `/login`, `/refresh`, `/logout`, `/auth/me`, `/auth/workspaces`, `/auth/switch-workspace`, `/workspaces/members`, `/knowledge-bases`, `/documents`, `/conversations`, `/prompts` (including immutable versions and runs), `/chat/completions`, `/usage`, and owner-visible `/audit-events`. OpenAPI is generated by FastAPI. Health endpoints are `/health/live` and `/health/ready`.

## Tests and checks

```powershell
cd backend; pytest
cd ..\frontend; npm run typecheck; npm run build
```

The backend tests cover API behavior, chunking, and provider response normalization. Run the commands above to check the current worktree.

## Environment

See `.env.example`. `DATABASE_URL`, `JWT_SECRET`, and `CORS_ORIGINS` are used by the current backend. Provider keys configure answer generation; Gemini embeddings require `ARC_EMBEDDINGS_ENABLED=true` and `GEMINI_API_KEY`. Keep real credentials in ignored local `.env`; never commit them. Never put real credentials in source control.

## Known limitations

- The “development retrieval” response is not a real LLM response. It ranks text passages by lexical overlap and returns evidence excerpts.
- Chunking uses overlapping character windows. Gemini embeddings and pgvector ranking are opt-in; PostgreSQL full-text ranking is combined with lexical phrase and term-rarity scoring. Provider-reported token counts are recorded when available, with word-count fallback. Reranking and context budgeting are pending.
- Registration creates an owner workspace. Owners and admins can add existing ARC users as members; email invitation delivery and ownership transfer remain pending. PostgreSQL tenant tables use forced row-level security through the restricted runtime role, in addition to API workspace filters.
- Refresh tokens are stored and rotated server-side. Set `ARC_AUTH_COOKIES=true` to use HttpOnly cookies; local Compose defaults to localStorage-compatible bearer tokens.
- Provider keys are environment-configured; encrypted per-workspace provider settings, cost accounting, and streamed chat are not implemented. Redis auth limits and scoped audit events are enabled in Compose. Original uploads are stored in a private S3-compatible bucket; extracted text and chunks remain in PostgreSQL.
- Production deployment is not ready.

## Roadmap

1. Add auth/session hardening, workspace membership, RLS, and isolation tests.
2. Move files to private object storage; make extraction and embedding jobs idempotent.
3. Add reranking, token-aware context budgeting, and semantic retrieval evaluation.
4. Add encrypted provider settings, reliable cost accounting, and streamed chat.
5. Expand ARC Eval with generation scoring and comparisons, then add controlled Agents and MCP tools.


Chat history can be persisted by creating a conversation with POST /api/v1/conversations, passing its conversation_id to /api/v1/chat/completions, and retrieving turns from GET /api/v1/conversations/{id}. Conversations are scoped to the signed-in workspace.


Refresh tokens are now stored as server-side sessions and rotated once at /api/v1/auth/refresh. Reuse of a rotated token is rejected. Logout revokes the presented refresh session. The browser retries an expired access token once and stores the rotated token pair locally; production should move this to secure, HTTP-only cookies before deployment.
