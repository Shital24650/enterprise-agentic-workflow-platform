# Enterprise Agentic Workflow Platform

A deterministic-first Python 3.11+ reference application demonstrating LangGraph orchestration, MCP tool serving, local RAG with ChromaDB, Sentence Transformers, RDFLib/SPARQL and FastAPI. All enterprise records are fictional fixtures. No live enterprise system or identity provider is configured.

## Verified architecture

- **FastAPI** validates workflow requests and authenticates the caller.
- **LangGraph** carries typed state through validation, intent classification, retrieval/tool execution and answer generation.
- **RAG-first path:** document and policy intents call `retrieve_rag`, which searches ChromaDB through `RAGPipeline`. Accepted chunks are passed as context to the response provider.
- **Fallback path:** an empty index, low-relevance result or RAG exception falls back to the local allowlisted synthetic document/policy tools. Ticket requests route to the synthetic ticket tool.
- **MCP adapter:** a separate stdio MCP server exposes three synthetic search tools; its client starts the server, discovers tools, validates the requested name/schema and invokes the selected tool. The current LangGraph fallback calls the local tool registry directly; it does **not** yet call the MCP client. This is an explicit integration boundary, not a hidden production connector.
- **RDFLib** models synthetic employee/department/policy relationships and executes SPARQL queries.

```mermaid
flowchart TD
    A[FastAPI request] --> B[Auth and validation]
    B --> C[LangGraph typed state]
    C --> D{Intent}
    D -->|Document or policy| E[Chroma RAG node]
    E -->|Relevant chunks| G[Grounded answer]
    E -->|Empty, weak or error| F[Allowlisted local fixture tool]
    D -->|Ticket| F
    F --> G
    G --> H[Structured response]
    I[MCP stdio server] <--> J[MCP discovery client]
    I --> K[Synthetic fixture tools]
    L[RDFLib graph and SPARQL] -. separate knowledge module .-> C
```

## Feature status and boundaries

| Capability | Status | Boundary |
|---|---|---|
| Typed LangGraph nodes, conditional edges, retry and step limit | Implemented | Deterministic rule-based routing; small demo graph |
| ChromaDB RAG inside LangGraph | Implemented | Must ingest documents; cosine distance threshold 0.70 is a demo heuristic |
| Local Sentence Transformer embeddings | Optional | Install `embeddings` extra; model weights may download on first use |
| MCP stdio server and discovery client | Implemented and integration-tested in CI | Synthetic tools only; graph fallback still calls local registry directly |
| RDF triples and SPARQL | Implemented | No OWL reasoner or domain-expert-validated ontology |
| OAuth 2.0 Authorization Code + PKCE S256 client | Implemented | Requires provider configuration; no live provider configured or contacted by CI |
| Demo bearer authentication | Implemented | Requires a non-empty environment secret; no usable hardcoded default |
| Deterministic mock LLM | Default | No paid API, key or card required; not a generative model |
| Gemini provider | Optional | Requires optional extra and user-provided API key |
| Golden evaluation | Implemented | 20 synthetic tool-routing cases |
| Retrieval evaluation | Implemented | 3 synthetic Chroma fixture queries; not a production benchmark |
| GitHub Actions | Implemented | Latest final-commit result is reported below and in Actions |

## Setup

Requires Python 3.11 or newer.

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev,embeddings]"
cp .env.example .env
```

The `embeddings` extra installs Sentence Transformers. It uses local model inference after the initial model download; no hosted embedding API is required. To run only the mock/API/MCP/test stack without local embedding inference, use `pip install -e ".[dev]"`. Chroma tests inject deterministic embeddings and do not download model weights.

Set a strong private `DEMO_BEARER_TOKEN` in `.env` before using `AUTH_MODE=demo`. The example file intentionally leaves this value blank. Never commit `.env`.

### Run the API

```bash
uvicorn app.main:app --reload
```

- Health: `GET http://127.0.0.1:8000/health`
- Workflow: `POST http://127.0.0.1:8000/api/v1/workflow`
- OpenAPI UI: `http://127.0.0.1:8000/docs`

```bash
curl -X POST http://127.0.0.1:8000/api/v1/workflow \
  -H "Authorization: Bearer $DEMO_BEARER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"What is the remote work policy?"}'
```

### Configure OAuth 2.0

The app is an OAuth client, not an authorization server. Configure a real provider's client ID, authorization/token/userinfo endpoints, redirect URI, provider-supported scope, and a long random `OAUTH_STATE_SECRET` in your private `.env`. Then set `AUTH_MODE=oauth` and register the exact callback URI with the provider. Use `OAUTH_COOKIE_SECURE=false` only for local HTTP development; use HTTPS and secure cookies outside localhost. See [Security and OAuth guide](docs/SECURITY.md).

The implementation uses Authorization Code + PKCE S256 and validates the state cookie. It stores the access token in an HttpOnly cookie and validates it via the configured userinfo endpoint. No real identity provider has been connected. JWT signature/issuer/audience validation, refresh/revocation, scopes/roles and production CSRF hardening remain out of scope.

### Ingest and query RAG documents

```python
from app.rag.pipeline import RAGPipeline

pipeline = RAGPipeline()
count = pipeline.ingest(["data/documents/remote_work.md"])
print(f"Indexed {count} chunks")
print(pipeline.search("remote work requirements", top_k=4))
```

Document and policy requests use this Chroma collection in LangGraph. If it is empty or returns no sufficiently relevant chunk, the workflow uses the local synthetic tool fallback. Ticket queries use the synthetic ticket tool.

### Run MCP server/client

```bash
python -m app.mcp.server
```

The stdio server is intended to be launched by an MCP client, not typed into interactively. Client example:

```python
import asyncio
from app.mcp.client import discover_tools_and_call

result = asyncio.run(discover_tools_and_call("search_documents", "security incident"))
print(result)
```

The server/client tools use fictional in-memory fixtures. They do not connect to Jira, ServiceNow, SharePoint, Workday or another external system.

### Run RDF/SPARQL

```python
from app.knowledge_graph.graph import build_enterprise_graph, employees_by_department

graph = build_enterprise_graph()
print(employees_by_department(graph, "Engineering"))
```

## Tests and evaluation

```bash
ruff check .
pytest -s -ra --cov=app --cov-report=term-missing
```

The suite covers agent routing/retry/step limits, Chroma-to-LangGraph grounding and fallback, MCP stdio discovery/invocation/invalid input/timeout, OAuth PKCE/state/token handling with mocked provider responses, API auth, RDF/SPARQL, RAG ingestion/storage and evaluation metrics.

### Actual verification results

**Final verification is pending** until the latest GitHub Actions run completes. Do not treat earlier cancelled runs as successful CI. The CI workflow runs Ruff, the complete pytest suite, prints the golden agent and RAG retrieval metrics, and uploads JUnit/coverage artifacts.

- Latest run: [GitHub Actions](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions)
- Test count, pass/fail/skip counts, coverage and metric values: update this section only from the completed final run.
- Local execution was not possible in the review environment because GitHub could not be cloned and the environment lacked LangGraph, MCP and ChromaDB dependencies.

## Known limitations and future work

1. LangGraph calls the local fixture tool registry, not the MCP client. Wire an authenticated MCP client adapter into the graph before claiming end-to-end agent-to-MCP integration.
2. No real enterprise connector or live OAuth provider is configured.
3. OAuth lacks provider-specific JWT/JWKS validation, scopes/roles, refresh-token rotation, revocation and a complete production CSRF strategy.
4. Chroma retrieval uses a fixed demo distance threshold and test-only deterministic hash embeddings; compare real local embedding models and tune retrieval with reviewed data.
5. No scanned-PDF OCR, tenant-aware document ACLs or production data deletion propagation.
6. RDF/OWL reasoning, domain expert review, persistent LangGraph checkpoints, observability, load tests, deployment and operational runbooks remain future work.

This is an interview-ready educational reference project, **not a production-ready enterprise platform**.

## Qualcomm role alignment

See [Job ID 3099872 gap analysis](docs/QUALCOMM_ROLE_GAP_ANALYSIS.md) and [interview questions](docs/INTERVIEW_QA.md). The project demonstrates relevant implementation patterns; it does not substitute for production integration or domain-expert collaboration.

## License

MIT
