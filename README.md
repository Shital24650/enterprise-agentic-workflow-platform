# Enterprise Agentic Workflow Platform

A deterministic-first Python 3.11+ reference application demonstrating LangGraph orchestration, MCP tools, local RAG, ChromaDB, Sentence Transformers, RDFLib/SPARQL and FastAPI. All enterprise records are fictional fixtures. The project does not connect to a real company system.

## Implementation status

| Capability | Status | Important boundary |
|---|---|---|
| Typed LangGraph workflow | Implemented | Deterministic rule-based intent classifier; bounded retry and step limit |
| Synthetic document, policy and ticket tools | Implemented | In-memory fictional fixtures |
| MCP server and client | Implemented | stdio transport; client discovers tools before invocation |
| RAG ingestion and chunking | Implemented | TXT/Markdown/PDF text extraction; scanned PDF OCR is not included |
| Local embeddings and ChromaDB | Implemented | Sentence Transformer model may download weights on first use |
| RDF graph and SPARQL | Implemented | RDF triples and query helpers; no OWL reasoner |
| FastAPI and demo bearer auth | Implemented | Educational shared-token example, not production OAuth |
| Deterministic mock LLM | Implemented | Default; no API key or paid credits |
| Gemini provider | Optional | Requires the optional extra and a user-supplied API key |
| Golden evaluation | Implemented | 20 synthetic labeled examples; metrics must be executed |
| GitHub Actions | Implemented | CI results are commit-specific; check Actions for actual outcome |

The vector RAG and RDF graph modules are independently callable. They are not yet fused into every LangGraph request. The agent workflow currently routes through the local synthetic search tools. This distinction is intentional and avoids claiming an integration that is not present.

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

The default provider is `LLM_PROVIDER=mock`. It is deterministic and requires no API key, credit card or paid API credits.

### Optional Gemini provider

```bash
pip install -e ".[dev,gemini]"
```

Set `LLM_PROVIDER=gemini` and `GEMINI_API_KEY` in your private local `.env` file. Never commit the key. Gemini is not needed for the test suite.

### Run the API

Set a private `DEMO_BEARER_TOKEN` in `.env`, then:

```bash
uvicorn app.main:app --reload
```

- Health: `GET http://127.0.0.1:8000/health`
- Workflow: `POST http://127.0.0.1:8000/api/v1/workflow`
- OpenAPI UI: `http://127.0.0.1:8000/docs`

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/workflow \
  -H "Authorization: Bearer $DEMO_BEARER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"What is the remote work policy?"}'
```

### Run the MCP server/client

```bash
python -m app.mcp.server
```

The stdio server is designed to be launched by an MCP client. See [MCP integration](docs/MCP_INTEGRATION.md) for a client example that discovers and invokes a tool.

### Run RAG ingestion/retrieval

```python
from app.rag.ingest import ingest_paths
from app.rag.store import ChromaDocumentStore

records = ingest_paths(["data/documents/remote_work.md"])
store = ChromaDocumentStore()
store.add_documents(records)
print(store.search("remote work requirements"))
```

The first use of Sentence Transformers may download local model weights. This is not a paid API, but it can require internet access initially.

### Run RDF/SPARQL

```python
from app.knowledge_graph.graph import build_enterprise_graph, employees_by_department

graph = build_enterprise_graph()
print(employees_by_department(graph, "Engineering"))
```

## Evaluation and tests

```bash
ruff check .
pytest -ra --cov=app --cov-report=term-missing
python -c "from app.evaluation.agent import evaluate_agent; from app.evaluation.golden_dataset import GOLDEN_CASES; print(evaluate_agent(GOLDEN_CASES))"
```

Metrics include tool-selection accuracy, evidence-backed task completion, agent failure rate, retrieval precision and recall. Do not infer scores from the presence of tests; execute the commands or inspect the matching GitHub Actions run.

## Architecture

```mermaid
flowchart TD
    A[FastAPI request] --> B[Validation and bearer auth]
    B --> C[LangGraph typed state]
    C --> D{Intent router}
    D --> E[Allowlisted synthetic tools]
    E --> F[Evidence context]
    F --> G[Deterministic mock or optional Gemini]
    G --> H[Structured response]
    I[MCP stdio server/client] -. exposes and discovers .-> E
    J[ChromaDB + local embeddings] -. independent RAG module .-> F
    K[RDFLib + SPARQL] -. independent graph module .-> F
```

See [Qualcomm Job ID 3099872 gap analysis](docs/QUALCOMM_ROLE_GAP_ANALYSIS.md), [architecture](docs/ARCHITECTURE.md), [API](docs/API.md), [MCP guide](docs/MCP_INTEGRATION.md), [RAG guide](docs/RAG.md), [knowledge graph](docs/KNOWLEDGE_GRAPH.md), [security](docs/SECURITY.md), [evaluation](docs/EVALUATION.md) and [testing](docs/TESTING.md).

## Repository structure

- `app/agents`: typed LangGraph state, nodes and graph.
- `app/mcp`: synthetic tool registry, MCP server and client.
- `app/rag`: extraction, chunking, local embeddings and ChromaDB.
- `app/knowledge_graph`: RDF graph and SPARQL.
- `app/api`: FastAPI routes and demo authentication.
- `app/evaluation`: golden dataset and evaluation metrics.
- `app/llm`: deterministic mock and optional Gemini adapter.
- `data/`: synthetic sample data.
- `tests/`: unit and integration tests.
- `docs/`: architecture, API, MCP, RAG, security, evaluation and interview guides.

## Security and limitations

This is an educational reference implementation, not a production identity or enterprise integration platform. The demo token is not OAuth 2.0. Do not index real company or personal data. Before production use, add identity-provider token validation, tool scopes, tenant-aware ACL filtering, audit trails, rate limits, TLS, monitoring, secret rotation, OCR if needed, and operational tests.

## Interview preparation

See [INTERVIEW_QA.md](docs/INTERVIEW_QA.md) for design explanations and candid limitations. [EXAMPLE_LOGS.md](docs/EXAMPLE_LOGS.md) labels its output as representative rather than a captured test transcript.

## License

MIT
