# Retrieval pipeline

ARC currently supports PDF, TXT, and Markdown uploads. The API checks workspace ownership, extension, size, and extracted text, stores the original in a private S3-compatible bucket, then creates a document record. In Compose it enqueues an ARQ job; the worker chunks normalized text and marks the document ready. Failed jobs are marked failed while ARQ retries them. Processing is idempotent after chunks have been written. The authenticated `/api/v1/documents/{id}/file` route returns the original only to its workspace.

## Retrieval

Queries only consider ready documents in the signed-in user's workspace and selected knowledge base. PostgreSQL full-text search and lexical term rarity/phrase scoring are combined with reciprocal-rank style scores. Gemini embeddings and pgvector cosine ranking can be enabled with `ARC_EMBEDDINGS_ENABLED=true`; this uses the Gemini embedding API during indexing and queries. The HNSW cosine index is installed by Alembic. Without embeddings, chat remains useful with lexical and full-text retrieval.

The top four passages are sent to the configured provider. The prompt marks source text as untrusted, requires answers to rely on evidence, and asks for inline citations. ARC removes citation labels that do not match retrieved passages and adds source labels when a provider omits them. The response includes source excerpts for inspection.

## Current limits

- Embedding generation is opt-in and requires a Gemini key; already indexed documents need a reindex workflow to gain embeddings.
- Passage chunks do not retain PDF page numbers, so citations identify document and chunk.
- Token accounting currently uses word counts, not provider-reported token totals.
- Reranking, query rewriting, threshold tuning, context deduplication, and a dedicated retrieval evaluation set remain future work.
