# Enterprise Agentic Workflow Platform

A deterministic-first enterprise agentic workflow application demonstrating Python, LangGraph, MCP, retrieval-augmented generation (RAG), ChromaDB, RDFLib and FastAPI. The repository uses synthetic enterprise fixtures only; it does not connect to real company systems.

## Project status

**Scaffold initialized — implementation is in progress.** The current baseline includes Python packaging, environment-driven settings, typed workflow state, a deterministic offline response provider, synthetic-data directories and a GitHub Actions quality workflow. LangGraph orchestration, MCP transport, vector retrieval, RDF queries, API routes, authentication and evaluation are planned implementation milestones, not yet claimed as complete.

## Design principles

- Offline and deterministic by default; no paid API key or credit card required.
- Optional Gemini integration is isolated behind environment configuration.
- Synthetic enterprise documents, policies and tickets only.
- Typed interfaces, bounded agent execution and explicit failure paths.
- No hardcoded credentials or claims of production integrations.
- Tests and metrics must be executed before reporting results.

## Technology

Python 3.11+, LangGraph, MCP Python SDK, FastAPI, ChromaDB, Sentence Transformers, RDFLib, pytest and GitHub Actions.

## Quick start

```bash
python -m venv .venv
# Linux/macOS
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -e ".[dev]"
cp .env.example .env
```

The local embedding model may download model weights on first use. This is a local-model setup, not a paid API service. The deterministic mock provider requires no external model credentials.

## Configuration

Copy `.env.example` to `.env`. Keep `.env` out of version control. The default `LLM_PROVIDER=mock` is intentionally offline. Gemini support is optional and must be explicitly configured with a private `GEMINI_API_KEY` after the provider adapter is implemented.

## Planned architecture

```mermaid
flowchart TD
    A[FastAPI request] --> B[Validation and authentication]
    B --> C[LangGraph typed workflow]
    C --> D{Intent router}
    D --> E[MCP tools]
    D --> F[RAG retrieval]
    D --> G[RDF knowledge graph]
    E --> H[Evidence assembly]
    F --> H
    G --> H
    H --> I[Deterministic or optional Gemini response]
    I --> J[Structured result and metrics]
```

## Repository layout

- `app/agents`: typed LangGraph workflow and nodes.
- `app/mcp`: MCP server, client and synthetic tools.
- `app/rag`: ingestion, chunking, embeddings and retrieval.
- `app/knowledge_graph`: RDF schema, graph and SPARQL.
- `app/api`: FastAPI routes and authentication examples.
- `app/evaluation`: golden dataset and retrieval/tool/task metrics.
- `app/llm`: deterministic mock and optional Gemini adapter.
- `data/`: synthetic sample documents, policies and tickets.
- `tests/`: unit, integration, MCP, RAG and workflow tests.
- `docs/`: architecture, security, implementation and interview guides.

## Testing

After implementation, run:

```bash
ruff check .
pytest -ra --cov=app --cov-report=term-missing
```

The CI workflow runs linting and pytest on pushes and pull requests to `main`. Test results will be reported only after an actual run; no passing result is implied by this scaffold.

## Security and data handling

This is an educational reference implementation, not a production identity platform. Authentication examples, demo tokens and synthetic employee records must not be treated as production-ready controls. Use secret environment variables, least privilege, strict input validation and safe tool allowlists. Never commit credentials or real enterprise data.

## OWL and RDF

The planned knowledge graph uses RDF triples to represent entities and relationships. OWL builds on RDF/RDFS with richer ontology constructs such as class/property axioms, equivalence, restrictions and logical inference. The implementation guide will distinguish stored RDF triples from any reasoning actually performed.

## Documentation

Implementation guides and interview preparation material will be added as the corresponding modules are completed.

## License

MIT
