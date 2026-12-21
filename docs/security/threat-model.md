# ARC security notes

## Implemented controls

- Argon2 password hashing, signed short-lived access tokens, persisted rotating refresh sessions, and server-side logout revocation. `ARC_AUTH_COOKIES=true` switches to HttpOnly access and refresh cookies; production mode marks them Secure and SameSite=Lax.
- Authenticated workspace ownership checks on knowledge base, document, conversation, and usage queries.
- Upload extension and size validation, basename sanitization, readable-text checks, and untrusted-source instructions in provider prompts.
- Explicit CORS origins and optional Redis-backed per-IP limits on registration, login, and refresh. Compose enables these limits; local non-Compose development can leave them disabled.
- Workspace-scoped audit records for registration/workspace creation, login, refresh/logout, knowledge-base creation, uploads, and completed chat requests. Owners can inspect the latest 100 events at `/api/v1/audit-events`.
- PostgreSQL RLS with forced workspace policies on knowledge bases, documents, chunks, usage, conversations, messages, and audit events. The API and worker connect as a non-superuser runtime role and use transaction-local workspace context.
- Workspace membership records support owner/admin/member roles. API tokens carry the selected workspace; owner/admin checks protect workspace administration and prompt/knowledge-base creation. Membership RLS allows records for the active workspace and the authenticated user's own memberships.
- Original uploads are stored in private S3-compatible storage and retrieved only through an authenticated workspace-scoped route.
- Production startup rejects the development JWT secret and wildcard CORS configuration.
- Citation labels are checked against retrieved source labels before returning a grounded answer.

## Remaining risks

This is still a development MVP and must not be used for sensitive production data. Compose defaults to bearer tokens in localStorage for local compatibility; set `ARC_AUTH_COOKIES=true` to use HttpOnly cookies. Membership invitations only add an existing ARC user; email delivery and ownership transfer are pending. RLS protects tenant tables when connected through `arc_runtime`, but automated PostgreSQL cross-tenant policy tests are not yet in the suite. Provider keys come from environment variables and are not stored per workspace or encrypted by ARC. Original files are stored privately, but extracted text remains in PostgreSQL and uploads are not malware-scanned. Provider cost accounting and deployment secret management are also pending.

Redis-backed auth limits fail closed with HTTP 503 if Redis is unavailable in a deployment where rate limiting is enabled. The current limit is per client IP and path, not account-wide.

## Before production

Enable secure same-site HttpOnly cookies, add email invitation delivery and ownership transfer, add automated PostgreSQL cross-workspace tests, add upload scanning, encrypt workspace provider credentials, and verify rate-limit behavior behind the intended proxy. Set `ARC_AUTH_COOKIES=true`, a unique 32-character-or-longer `JWT_SECRET`, `ARC_ENV=production`, and explicit `CORS_ORIGINS`.
