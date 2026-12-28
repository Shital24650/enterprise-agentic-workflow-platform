# Testing guide

## Install CI/test dependencies

```bash
python -m pip install -e ".[dev]"
```

CI intentionally does not install the optional Sentence Transformer model stack. ChromaDB integration tests inject deterministic test vectors and require no model download or paid API key.

To run the real local embedding adapter outside CI:

```bash
python -m pip install -e ".[embeddings]"
```

The first model use may download weights from the model registry.

## Run quality checks

```bash
ruff check .
pytest -s -ra --cov=app --cov-report=term-missing
```

The suite covers:
- Mock provider behavior and LLM provider selection.
- LangGraph routing, RAG source propagation, empty/error fallback, retry and execution limits.
- MCP stdio startup, tool discovery, schema validation, invocation, invalid arguments, protocol errors and timeouts.
- OAuth PKCE challenge/state, code exchange, userinfo validation, HttpOnly/Secure cookie behavior, expired/missing token rejection and fail-closed configuration.
- RDF/SPARQL, API validation/authentication, RAG extraction/chunking, ChromaDB retrieval and golden evaluation.

## Evaluation outputs

CI runs the 20-case tool-routing golden dataset and the 3-query Chroma retrieval evaluation. Pytest prints `AGENT_GOLDEN_METRICS` and `RAG_RETRIEVAL_METRICS` in the workflow log. The RAG fixture uses deterministic token-hash embeddings; its scores do not measure the optional Sentence Transformer model.

## CI artifacts

GitHub Actions installs `.[dev]`, runs Ruff and pytest, then uploads JUnit XML and coverage XML. Inspect the exact completed workflow run and artifact for test counts, skipped tests and line coverage. A cancelled or pending run is not a pass. No real OAuth provider or enterprise API is contacted by CI.
