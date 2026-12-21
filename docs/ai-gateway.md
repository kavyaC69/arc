# AI gateway

The API currently supports Gemini, Anthropic Messages, and OpenAI-compatible chat completions through a shared request/response boundary. Configure `ARC_LLM_PROVIDER` as `auto`, `gemini`, `anthropic`, `openai`, or `none`. `auto` selects the first provider with a configured key in Gemini, Anthropic, OpenAI order. It does not silently try another provider after a generation failure.

Set `ARC_LLM_FALLBACK_PROVIDER` to a specific provider to enable explicit fallback. Transient provider errors (timeouts, rate limits, and server errors) receive up to three bounded attempts before fallback. Credentials are read only from backend environment variables and never returned by the provider status endpoint.

Responses are normalized to text. When the provider supplies usage counts, ARC records those counts; otherwise it records a word-count estimate. Request latency and provider/model identifiers are saved with the workspace usage event. Provider pricing and cost totals are not yet implemented.

Prompt Studio stores workspace-scoped prompt drafts and immutable versions. A run uses the selected current version, submits the system prompt and user template to the configured gateway, and records provider usage. Use `{{question}}` in the user template as the test input placeholder. Runs require a real configured provider; no mock output is presented as a model response.

Gemini embeddings use `GEMINI_EMBEDDING_MODEL` and are enabled separately with `ARC_EMBEDDINGS_ENABLED=true`. This incurs provider usage during indexing and chat queries.

## Remaining gateway work

Workspace-specific encrypted credentials, connection-validation UI, streaming, per-provider generation options, formal adapter classes, provider cost catalog, and evaluation comparisons remain planned.
