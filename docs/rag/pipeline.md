# Retrieval pipeline

The current development path extracts text on upload and divides it into overlapping character windows at query time. It counts question terms in each window and returns up to four matching source excerpts. No match produces an explicit insufficient-context response. The `mock: true` response field and UI development label distinguish this from LLM output.

The production pipeline is planned as asynchronous extraction, token-aware chunking, dimension-validated embeddings, PostgreSQL full-text and pgvector retrieval, reciprocal-rank fusion, context budgeting, provider-backed generation, and citation validation. Uploaded text must remain untrusted evidence; it cannot change system instructions. None of those advanced stages should be described as active until implemented and tested.
