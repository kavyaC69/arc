# ARC architecture

ARC is a modular monolith. FastAPI handles authentication, workspace-scoped data access, document processing, retrieval, provider calls, and usage events. Next.js provides the workspace interface. PostgreSQL stores account, knowledge, conversation, prompt, and usage data; Redis powers ARQ and auth rate limits. LocalStack S3 stores original uploads.

## Current data flow

1. Registration creates a user, initial workspace, and owner membership. Users may join multiple workspaces, switch active workspace, and receive owner/admin/member permissions. Bearer access tokens or optional HttpOnly cookies and server-side rotating refresh sessions secure requests.
2. Upload verifies access to a knowledge base, checks extension and size, extracts text, and enqueues an ARQ job in Compose.
3. Original uploads are stored in private S3-compatible storage. The worker creates overlapping chunks and optional Gemini embeddings. PostgreSQL full-text and lexical retrieval always remain available; pgvector ranking is opt-in.
4. Chat selects workspace-scoped passages, sends them as untrusted evidence to a configured provider, validates citation labels, persists the conversation, and records provider usage and latency.
5. Prompt Studio saves workspace-scoped prompt versions and sends test runs through the same provider gateway.
6. ARC Eval stores workspace-scoped datasets and runs deterministic lexical reference matching against a selected knowledge base.

## Infrastructure

- FastAPI and SQLAlchemy async for the API and data access.
- PostgreSQL 16 with pgvector, Alembic migrations, and forced tenant row-level security through a non-superuser runtime role.
- Redis 7 for the ARQ queue and per-IP auth limits in Compose.
- ARQ worker for asynchronous indexing and retry behavior.
- Next.js App Router and TypeScript for the frontend.
- Gemini, Anthropic, and OpenAI-compatible HTTP provider integrations.

## Planned boundaries

Provider adapters remain in `backend/app/main.py` while their common behavior is proven. Future work can split auth, knowledge, retrieval, gateway, and usage modules into packages. Eval currently measures retrieval only with lexical reference matching; generation scoring and comparisons, Agents, and MCP remain future work. Prompt Studio versioning and private object storage are implemented; provider-key vaulting remains future work.
