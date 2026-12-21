# Retrieval pipeline

The current implementation has two paths:

1. In Compose, the API extracts supported PDF, text, and Markdown uploads, stores extracted text in PostgreSQL, and enqueues indexing through Redis/ARQ.
2. The worker writes normalized overlapping text chunks and marks the document ready. Queue submission failures mark the document failed.
3. Direct tests use the same idempotent processing function inline.
4. Chat ranks workspace-scoped chunks by term rarity and an exact-phrase bonus, then returns citations for the retrieved passages.
5. When configured, Gemini generates an answer from those retrieved passages and is instructed to treat their content as untrusted evidence.

Embedding generation, pgvector indexes, PostgreSQL full-text search, rank fusion, asynchronous extraction, object storage, and citation validation are still pending. The current retrieval is lexical and should not be described as vector or hybrid retrieval.
