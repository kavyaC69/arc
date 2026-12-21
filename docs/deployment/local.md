# Local deployment

Run `Copy-Item .env.example .env` and `docker compose up --build`. The application listens on frontend `3000`, backend `8000`, PostgreSQL `5432`, Redis host `6380` (container `6379`), and LocalStack S3 on `4566`.

The Docker daemon must be running first. Compose health-checks PostgreSQL and Redis before starting the API. LocalStack is provisioned but not connected to document uploads. Production deployment needs migration execution, durable secret management, hardened credentials and cookies, TLS, backups, monitoring, and a completed tenant security review. Current code is not production-ready.
