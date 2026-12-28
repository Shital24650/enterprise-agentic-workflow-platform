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
- OAuth PKCE challenge/state, code exchange, userinfo validation, HttpOnly/Secure cookie behavior, expiry validation, expired/missing token rejection and fail-closed configuration.
- RDF/SPARQL, API validation/authentication, RAG extraction/chunking, ChromaDB retrieval and golden evaluation.

## Latest measured CI results

Verified run: [GitHub Actions run 52237628048](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52237628048), tested commit `4a49524b90056209186144eacd1dc09fa077c9e9`.

| Python | Ruff | Tests | Skipped | Line coverage |
|---|---|---:|---:|---:|
| 3.11.18 | Passed | 60 passed | 0 | 86.88% |
| 3.14.11 | Passed | 60 passed | 0 | 86.55% |

Both matrix jobs completed successfully and uploaded JUnit and coverage artifacts. Python 3.14 reported one third-party ChromaDB deprecation warning; the Python 3.11 pytest summary reported none. GitHub Actions also emitted Node.js deprecation notices from the runner actions.

## Evaluation outputs

CI runs the 20-case tool-routing golden dataset and the 3-query Chroma retrieval evaluation. Measured outputs on the linked run:

- Tool-selection accuracy: 1.00 (20 synthetic cases).
- Task-completion rate: 1.00 (20 synthetic cases).
- Agent failure rate: 0.00 (20 synthetic cases).
- RAG precision: 1.00 (3 deterministic Chroma fixture queries).
- RAG recall: 1.00 (3 deterministic Chroma fixture queries).

These are controlled synthetic fixture regressions, not production model-quality scores. The RAG fixture uses deterministic token-hash vectors; it does not measure the optional Sentence Transformer model.

No real OAuth provider or enterprise API is contacted by CI. Check the latest Actions run before quoting results for a newer commit.
