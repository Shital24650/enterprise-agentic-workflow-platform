# Enterprise Agentic Workflow Platform

A deterministic-first Python 3.11+ reference application demonstrating a LangGraph agent workflow, MCP stdio tools, ChromaDB-backed RAG, local Sentence Transformers, RDFLib/SPARQL, FastAPI and an optional OAuth 2.0 Authorization Code + PKCE client.

**All enterprise records are synthetic.** No real company system, identity provider or production deployment is connected.

## Working features

| Capability | Implementation | Boundary |
|---|---|---|
| LangGraph workflow | Typed state, validation, intent routing, Chroma RAG, RDF/SPARQL lookup, MCP tool node, bounded retry, local fallback and answer node | Rule-based intent classifier |
| RAG | TXT/Markdown/PDF extraction, overlapping chunks, ChromaDB persistence, similarity retrieval and graph integration | CI injects deterministic vectors; real Sentence Transformer model is optional |
| MCP | stdio server, three tools, graph-integrated discovery, input/output validation, bounded retry and timeout tests | Synthetic data only; local deterministic fallback after MCP failure |
| Authentication | Demo bearer mode fails closed without configured secret; OAuth Authorization Code + PKCE S256 client | OAuth provider must be configured; no auth server, refresh/revocation or fine-grained scopes |
| API | FastAPI liveness, readiness, metrics and authenticated workflow endpoints; OAuth routes | Local app; no hosted deployment |
| Observability | JSON request logs, request/trace IDs, parent-linked workflow/RAG/MCP/RDF/OAuth spans, bounded process-local metrics and optional OTLP/HTTP traces | In-process metrics; no shared multi-worker backend |
| Load testing | Fixed synthetic workload with warm-up, concurrency, request-count and duration profiles, latency percentiles, throughput, timeout/failure rates and runtime metadata | CI smoke measurements are runner-specific, not production capacity data |
| Deployment | Non-root Docker image, Compose health checks and local deploy/rollback helper | Local container path; no hosted deployment verified |
| Evaluation | 20-case tool golden dataset; tool selection, completion and failure metrics; 3-case Chroma precision/recall regression | Small synthetic fixtures, not a production benchmark |
| Knowledge graph | RDF employee/department/policy triples queried by a LangGraph node for department questions | Synthetic RDF/SPARQL facts; no OWL reasoner |
| CI/CD | GitHub Actions runs Ruff, pytest on Python 3.11/3.14, a synthetic API load test, Compose validation and a Docker image build | CI validation does not deploy to a hosted environment |

## Quick start

Python 3.11 or newer:

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1

python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
```

### Demo authentication

The repository intentionally has **no default working bearer token**. Set a private random token in your untracked `.env` file. Set `MCP_ENABLED=false` to force local-only deterministic tool execution:

```dotenv
AUTH_MODE=demo
DEMO_BEARER_TOKEN=replace-with-a-long-random-secret
LLM_PROVIDER=mock
```

If demo auth is selected without a token, the API fails closed with HTTP 503.

### Run the API

```bash
uvicorn app.main:app --reload
```

- Liveness: `GET http://127.0.0.1:8000/health`
- Readiness: `GET http://127.0.0.1:8000/ready`
- Operational metrics: `GET http://127.0.0.1:8000/metrics`
- Workflow: `POST http://127.0.0.1:8000/api/v1/workflow`
- OpenAPI UI: `http://127.0.0.1:8000/docs`

```bash
curl -X POST http://127.0.0.1:8000/api/v1/workflow \
  -H "Authorization: Bearer $DEMO_BEARER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"What is the remote work policy?"}'
```

### OAuth 2.0 Authorization Code + PKCE

Configure `OAUTH_CLIENT_ID`, `OAUTH_AUTHORIZATION_URL`, `OAUTH_TOKEN_URL`, `OAUTH_USERINFO_URL`, `OAUTH_REDIRECT_URI` and `OAUTH_STATE_SECRET` in `.env`, then set `AUTH_MODE=oauth`. Register the exact redirect URI with your identity provider.

- `GET /oauth/authorize`
- `GET /oauth/callback`
- `GET /oauth/session`
- `POST /oauth/logout`

Use `OAUTH_COOKIE_SECURE=true` over HTTPS. For local HTTP development only, set it to false. CI tests mock provider responses; no credentials are included. See [Security and OAuth](docs/SECURITY.md).

### MCP server and client

The stdio server exposes synthetic document, policy and ticket tools:

```bash
python -m app.mcp.server
```

Use `app.mcp.client.discover_tools_and_call` from an async Python context to start the server, discover its tools and invoke one. The LangGraph tool node now uses this MCP client by default, retries once, then falls back to the deterministic local registry. `MCP_ENABLED=false` or `run_workflow(..., enable_mcp=False)` selects local-only mode for offline evaluation. See [MCP integration](docs/MCP_INTEGRATION.md).

### RAG ingestion and local embeddings

Install the optional Sentence Transformers extra only when using real local embeddings:

```bash
pip install -e ".[embeddings]"
```

Then ingest documents:

```python
from app.rag.pipeline import RAGPipeline

pipeline = RAGPipeline()
count = pipeline.ingest(["data/documents/remote_work.md"])
print("chunks:", count)
print(pipeline.search("remote work requirements"))
```

For document and policy intents, the LangGraph workflow calls this Chroma-backed retrieval pipeline. Relevant chunks and source IDs are passed into answer generation. Empty or failed retrieval routes to MCP tool execution; MCP failure after one retry falls back to the deterministic local registry. The first real embedding operation may download model weights; there is no paid embedding API.

### RDF/SPARQL

```python
from app.knowledge_graph.graph import build_enterprise_graph, employees_by_department

graph = build_enterprise_graph()
print(employees_by_department(graph, "Engineering"))\n\n# Department questions also route through the LangGraph RDF/SPARQL node.
```

## Verified CI results

**Verified GitHub Actions run:** [Run #180 — CI](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52243712917)  
**Tested commit:** `33d11f1bdb0f4168e77dcf20647bd36c791687ba`  
**Workflow conclusion:** success; both Python test jobs, synthetic load test, Compose validation and container image build completed successfully.

| Python | Ruff | Tests | Skipped | Line coverage |
|---|---:|---:|---:|---:|
| 3.11.18 | Passed | 69 passed | 0 | 85% |
| 3.14.11 | Passed | 69 passed | 0 | 84% |

Python 3.14 reported one warning. JUnit and coverage reports were uploaded for both versions. The 20-case agent golden set and three-query deterministic RAG regression remain synthetic fixture evaluations, not production model-quality results.

The CI load-test job used the deterministic mock workflow, four fixed synthetic queries, 5 warm-up requests, then 100 measured requests at concurrency 10. It observed 172.871 requests/second, 56.603 ms mean latency, 74.666 ms p95 latency and zero failures on the GitHub-hosted runner. Full percentiles and environment details are recorded in [Operations](docs/OPERATIONS.md). This is a runner smoke measurement, not a production capacity claim.

Artifacts: [Python 3.11 tests](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52243712917/artifacts/18028198245), [Python 3.14 tests](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52243712917/artifacts/18027524472), [synthetic load-test JSON](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52243712917/artifacts/18029486803).

The load-test job generates its demo bearer token at runtime; no fixed credential is stored in the workflow. These results apply to the exact tested commit linked above. CI does not contact a real OAuth provider or enterprise API, and the Docker job builds an image without deploying it.

## Tests and evaluation

```bash
ruff check .
pytest -s -ra --cov=app --cov-report=term-missing
```

CI prints:
- `AGENT_GOLDEN_METRICS`: 20 synthetic tool-routing cases.
- `RAG_RETRIEVAL_METRICS`: three labeled Chroma retrieval cases.

The CI workflow uploads a JUnit XML report and coverage XML. Do not quote a test count or score without checking the latest completed run and its artifact: [GitHub Actions](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions).


## Operations and load testing

The application emits JSON logs and correlates requests with `X-Request-ID` and trace IDs. LangGraph workflow/node execution, RAG retrieval, MCP client/server operations, RDF/SPARQL and OAuth operations emit trace-span lifecycle events. `/metrics` exposes allowlisted, cardinality-bounded process-local counters and latency aggregates; `/ready` checks local Chroma availability. Optional OTLP/HTTP export is enabled with `pip install -e ".[observability]"` and `OTEL_ENABLED=true`. For Compose images, set `INSTALL_OBSERVABILITY=true` at build time.

Run a reproducible synthetic load profile after starting the API and exporting a private local bearer token:

```bash
export DEMO_BEARER_TOKEN='your-local-secret'
python -m app.loadtest --profile smoke --requests 200 --concurrency 10 --warmup 5 --output loadtest-results.json
# Longer-duration stress profile (default 300 seconds):
python -m app.loadtest --profile stress --concurrency 25 --warmup 10 --output stress-results.json
```

The script reports observed throughput, mean/p50/p95/p99/max latency and HTTP failure rate. A measured CI runner smoke profile is recorded in [Operations](docs/OPERATIONS.md); it is not a production capacity benchmark.

## Container deployment

```bash
cp .env.example .env
# Set a unique DEMO_BEARER_TOKEN in the untracked .env file.
sh scripts/deploy_compose.sh
```

Compose binds to loopback by default. Use TLS and an appropriate production identity/authorization design before remote exposure. The helper verifies liveness/readiness and attempts to restore the previous local image if the new container fails verification. No hosted deployment is implied. See [Operations](docs/OPERATIONS.md).

## Architecture

```mermaid
flowchart TD
    A[FastAPI] --> B{Authentication}
    B -->|Demo bearer| C[Validation]
    B -->|OAuth PKCE session| C
    C --> D[LangGraph typed state]
    D --> E{Intent}
    E -->|Document or policy| F[Chroma RAG retrieval]
    F --> G{Relevant evidence?}
    G -->|Yes| I[Grounded answer]
    G -->|No or error| H[Allowlisted synthetic tools]
    E -->|Ticket| H
    H --> I
    I --> J[Structured response + source IDs]
    K[MCP stdio server/client] -. independent discovery and tool invocation .-> H
    L[RDFLib + SPARQL] -. separately callable knowledge graph .-> J
```

## Simulated, optional and unimplemented

**Simulated:** employee policies, documents and support tickets are fictional fixtures; the default LLM is deterministic and does not perform generative reasoning.

**Optional:** Sentence Transformers local model weights (`.[embeddings]`) and Gemini (`.[gemini]` plus a user-supplied API key). Neither is required for CI or the mock workflow.

**Not implemented:** real enterprise connectors, remote authenticated MCP transport, production OAuth/authorization server, refresh-token rotation, provider revocation, JWT signature validation, tenant-aware document ACLs, OWL reasoner, Temporal/Airflow orchestration, hosted production deployment and shared external metrics backend.

## Known limitations and future improvements

- Compare at least two real embedding models on a larger reviewed dataset and tune the relevance threshold.
- Add domain-reviewed and adversarial golden cases; monitor model-version regressions.
- Add a real read-only enterprise connector in a sandbox, with scopes and audit events.
- Add OWL ontology constraints/reasoning and integrate RDF retrieval only where graph relationships add value.
- Harden OAuth with provider-specific issuer/audience/scope validation, refresh/revocation and production CSRF review.
- Add tenant isolation, document ACL filtering, PII controls, rate limits, OTLP trace export, shared metrics, and hosted deployment automation.
- PDF extraction does not OCR scanned pages; chunking is character-based.

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API](docs/API.md)
- [MCP integration](docs/MCP_INTEGRATION.md)
- [RAG](docs/RAG.md)
- [Knowledge graph](docs/KNOWLEDGE_GRAPH.md)
- [Knowledge placement decisions](docs/KNOWLEDGE_DECISIONS.md)
- [Security and OAuth](docs/SECURITY.md)
- [Evaluation](docs/EVALUATION.md)
- [Testing](docs/TESTING.md)
- [Operations, load testing and deployment](docs/OPERATIONS.md)

## License

MIT
