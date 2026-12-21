# ARC architecture

ARC is organized as a modular monolith. FastAPI owns HTTP validation, authentication, workspace filtering, data access, and AI workflow boundaries. Next.js presents authenticated workspace flows. PostgreSQL is the source of truth; Redis and an S3-compatible LocalStack service are provisioned for planned background processing and private file storage.

The current implemented path is registration/login → workspace-scoped knowledge base → validated upload and extraction → lexical passage lookup → citation excerpt response → usage event. Retrieval is deliberately labeled development mode. The API modules remain in one file while boundaries are proven; split them into auth, knowledge, retrieval, gateway, and usage packages as those modules become real.

## Data flow

1. The client submits credentials to the versioned REST API.
2. The API issues a signed bearer token and associates records with the server-derived workspace ID.
3. Upload checks workspace ownership of the selected knowledge base, validates extension and size, and extracts PDF or UTF-8 text.
4. Chat looks up only documents whose workspace and knowledge-base IDs match the authenticated user, ranks passages by term overlap, and returns source excerpts.

## Planned boundaries

- API schemas and dependencies: `backend/app/api/`.
- Provider adapters and common generation interface: `backend/app/modules/ai_gateway/`.
- Chunking, embeddings, and retrieval: `backend/app/modules/knowledge/` and `retrieval/`.
- ARQ jobs: `backend/app/workers/`.
- Alembic migrations: `backend/migrations/`.

These packages are future organization targets, not implemented modules.


Conversation records and their user/assistant messages are persisted with workspace and knowledge-base scoping. Citation JSON is stored on assistant messages. Conversation creation, listing, and detail routes are available under /api/v1/conversations.
