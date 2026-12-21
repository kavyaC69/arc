# ARC security notes

## Current controls

- Passwords use the Argon2 password hashing recommended by `pwdlib`.
- API operations require a signed bearer token except health endpoints and registration/login.
- Workspace IDs used for knowledge-base and document queries come from the authenticated user record, not request bodies.
- Upload filenames are reduced to a basename; allowed extensions are PDF, TXT, and Markdown, with a 12 MiB limit.
- Source text is presented as untrusted evidence.

## Open risks

This is not production security. The default JWT secret is a development placeholder; refresh tokens are not persisted/revoked; the frontend keeps access tokens in localStorage; role checks and memberships are absent; RLS is absent; provider credential encryption and audit logs are absent; upload files/content are not isolated in object storage; and rate limits are absent. Use only local development data until these are addressed.

## Required hardening

Require validated secrets, use secure same-site HttpOnly cookies or a hardened token strategy, persist rotating refresh sessions, add workspace membership and role checks, enforce tenant isolation at the database layer with transaction-scoped context, add upload content/type scanning and private object storage, configure explicit CORS and rate limits, and test cross-workspace reads/writes before deployment.
