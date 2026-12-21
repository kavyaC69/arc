# Local deployment

Run `Copy-Item .env.example .env` and `docker compose up --build`. The application listens on frontend `3000`, backend `8000`, PostgreSQL `5432`, Redis host `6380` (container `6379`), and LocalStack S3 on `4566`.

The Docker daemon must be running first. Compose health-checks PostgreSQL and Redis before starting the API and ARQ worker. Alembic migrations run during API startup; run `docker compose exec backend alembic current` to inspect the database revision. LocalStack is provisioned but not connected to document uploads.

Gemini embeddings are opt-in. Set `ARC_EMBEDDINGS_ENABLED=true` in `.env` with a valid `GEMINI_API_KEY` to embed newly indexed chunks and use pgvector ranking. This triggers provider usage during ingestion and queries. Existing chunks need reindexing to receive vectors.

Production deployment still needs durable secret management, hardened credentials and cookies, TLS, backups, monitoring, a completed tenant security review, and a controlled migration release process. Current code is not production-ready.
