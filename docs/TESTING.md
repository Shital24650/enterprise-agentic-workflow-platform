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
- MCP stdio startup, tool discovery, input/output schema validation, malformed responses, server unavailable, invocation, protocol errors and timeouts.
- LangGraph-to-MCP real subprocess round trip, bounded retry, deterministic local fallback and explicit offline mode.
- RDF/SPARQL department lookup through LangGraph, unknown entity handling and invalid ontology fact rejection.
- OAuth PKCE challenge/state, code exchange, userinfo validation, HttpOnly/Secure cookie behavior, expiry validation, expired/missing token rejection and fail-closed configuration.
- RDF/SPARQL, API validation/authentication, RAG extraction/chunking, ChromaDB retrieval and golden evaluation.
- Structured JSON formatting, nested trace-span success/failure accounting, optional OTLP disabled/exporter-failure behavior, OAuth spans, request correlation IDs, readiness and metrics endpoints.
- Metric name/label allowlists, dynamic label normalization, cardinality limits and dropped-sample accounting.
- Deterministic load-test workload, configurable duration/concurrency, percentile calculations, timeout/failure reporting and runtime metadata.
- Compose deployment smoke and fault-injected rollback control-flow script.

## Latest measured CI results

Verified run: [GitHub Actions run #52248777031](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52248777031), tested commit `d86b8dc106f16bf243d3011a172a6ba18750cfc2`.

| Python | Ruff | Tests | Skipped | Line coverage |
|---|---|---:|---:|---:|
| 3.11.18 | Passed | 85 passed | 0 | 83% |
| 3.14.11 | Passed | 85 passed | 0 | 83% |

Both matrix jobs completed successfully and uploaded JUnit and coverage artifacts. Python 3.14 reported one third-party ChromaDB deprecation warning. The load-test job passed both a 100-request smoke profile and a 10-second duration profile with zero HTTP failures and zero timeouts. The container job validated Compose configuration, built the Docker image, started an ephemeral Compose service, passed health/readiness checks, and completed an authenticated synthetic workflow request through MCP. The rollback control-flow script passed using mocked Docker/curl commands.

Artifacts: [Python 3.11 test report](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52248777031/artifacts/18030933058), [Python 3.14 test report](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52248777031/artifacts/18030632620), [load-test reports](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52248777031/artifacts/18030787188).

## Evaluation outputs

CI runs the 20-case tool-routing golden dataset and the 3-query Chroma retrieval evaluation. Measured outputs on the linked run:

- Tool-selection accuracy: 1.00 (20 synthetic cases).
- Task-completion rate: 1.00 (20 synthetic cases).
- Agent failure rate: 0.00 (20 synthetic cases).
- RAG precision: 1.00 (3 deterministic Chroma fixture queries).
- RAG recall: 1.00 (3 deterministic Chroma fixture queries).

These are controlled synthetic fixture regressions, not production model-quality scores. The RAG fixture uses deterministic token-hash vectors; it does not measure the optional Sentence Transformer model.

No real OAuth provider or enterprise API is contacted by CI. The container-build job builds the image and starts an ephemeral local Compose deployment for health/readiness and authenticated synthetic workflow smoke checks; it does not deploy to a hosted environment. Check the latest Actions run before quoting results for a newer commit.

## Operational test and load-test commands

Run the focused operational tests:

```bash
pytest -q tests/unit/test_observability.py tests/unit/test_loadtest.py tests/integration/test_operational_endpoints.py tests/integration/test_api.py
```

For an actual API load test, start the application with deterministic mock mode and a private bearer token, then run:

```bash
export DEMO_BEARER_TOKEN='your-local-secret'
python -m app.loadtest --profile smoke --requests 200 --concurrency 10 --warmup 5 --output loadtest-results.json

# Five-minute stress profile (adjust concurrency for the target host):
python -m app.loadtest --profile stress --concurrency 25 --warmup 10 --output stress-results.json
```

The report contains measured wall time, throughput, mean/p50/p95/p99/max latency, HTTP status counts and failure rate. Record CPU, memory, OS, Python version, commit SHA and configuration (never secret values) alongside any reported benchmark. CI runs a small 100-request synthetic smoke profile to catch functional failures. Its latency values are runner-specific and must not be used as capacity comparisons; use controlled target hardware for performance benchmarking.
