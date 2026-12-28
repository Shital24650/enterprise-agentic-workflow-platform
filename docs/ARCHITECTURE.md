# Architecture

## Runtime flow

```mermaid
flowchart TD
    Client[API client] --> Auth[Bearer authentication]
    Auth --> Validate[Pydantic validation]
    Validate --> Graph[LangGraph typed state]
    Graph --> Classify[Intent classifier]
    Classify --> Route{Allowlisted tool}
    Route --> MCP[MCP tools / synthetic fixtures]
    Route --> RAG[ChromaDB + local embeddings]
    Route --> KG[RDFLib + SPARQL]
    MCP --> Evidence[Evidence context]
    RAG --> Evidence
    KG --> Evidence
    Evidence --> LLM[Deterministic mock LLM]
    LLM --> Result[Structured result]
```

The currently wired workflow uses the local synthetic search functions as tool adapters. MCP server/client transport is implemented separately and is tested as a stdio round trip. RAG and RDF components are independently callable modules; the workflow does not yet fuse vector retrieval and graph traversal into every request. This distinction is deliberate: a module being present does not mean it is integrated into the graph.

## Components

| Component | Responsibility |
|---|---|
| FastAPI | Request validation and HTTP boundary |
| Auth dependency | Demo bearer-token check |
| LangGraph | State transitions, routing, retry and termination |
| Synthetic tool registry | Fixed document/policy/ticket search |
| MCP server/client | Tool exposure and discovery/invocation over stdio |
| ChromaDB | Persistent local vector collection |
| Sentence Transformers | Local embedding generation |
| RDFLib | Entity relationships and SPARQL |
| Evaluation | Golden examples and retrieval/task metrics |

## Failure behavior

Invalid input terminates before tool invocation. Tool adapter exceptions are recorded and retried once. Exhausted errors and execution-limit violations terminate with a failure status. Missing evidence produces a no-evidence response rather than fabricated facts.
