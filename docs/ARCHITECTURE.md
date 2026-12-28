# Verified architecture

## Request path

```mermaid
flowchart TD
    Client[API client] --> Auth{AUTH_MODE}
    Auth -->|demo| Bearer[Configured bearer check]
    Auth -->|oauth| OAuth[OAuth PKCE session + userinfo verification]
    Bearer --> Validate[Pydantic validation]
    OAuth --> Validate
    Validate --> Graph[LangGraph typed state]
    Graph --> Classify[Intent classifier]
    Classify --> RAG[Chroma RAG retrieval node]
    RAG --> Match{Relevant chunks?}
    Match -->|yes| Context[Retrieved source context]
    Match -->|no or RAG error| MCP[MCP discovery and invocation]
    Classify -->|ticket intent or evaluation bypass| MCP
    MCP -->|Unavailable after bounded retry| LocalTools[Deterministic local synthetic fallback]
    Classify -->|Department/team question| RDF[RDFLib SPARQL node]
    Context --> LLM[Deterministic mock or optional Gemini]
    LocalTools --> LLM
    RDF --> LLM
    LLM --> Result[Structured result + source IDs]
```

For document and policy intents, the graph calls `RAGPipeline.search(query, top_k=4)`. It filters returned chunks using a fixed demo cosine-distance threshold of 0.70, passes accepted chunk text and IDs into workflow state, and supplies that context to the answer node. Empty, irrelevant or failed retrieval routes to the corresponding MCP tool. Ticket intents route directly to MCP. After one bounded retry, an unavailable or invalid MCP response falls back to the deterministic local tool registry. The golden tool-routing evaluation explicitly disables RAG so its results do not depend on a developer's persistent local Chroma collection.

## MCP boundary

The LangGraph tool node maps the selected local intent to an MCP tool, starts the stdio server process, initializes a session, discovers advertised tools, validates the input schema and validates returned record IDs/text. The whole operation has a hard timeout and one retry with bounded exponential backoff. If MCP remains unavailable, the graph executes the deterministic local tool registry and records `execution_mode=local_fallback`. `MCP_ENABLED=false` selects local-only mode for offline evaluation. MCP subprocess logs inherit request, trace and parent-span identifiers for correlation.

## Components and boundaries

| Component | Responsibility | Boundary |
|---|---|---|
| FastAPI | Request validation and HTTP boundary | Local app; no deployment claimed |
| Auth | Demo bearer or OAuth Authorization Code + PKCE client | OAuth requires a user-configured provider; not an authorization server |
| LangGraph | Typed state, RAG-first routing, MCP tool execution, bounded retry and local fallback | Rule-based classifier; MCP subprocess per tool request |
| ChromaDB | Persistent local vector collection | Local filesystem; no tenant ACL |
| Sentence Transformers | Local embeddings | Optional `.[embeddings]` extra; first use may download weights |
| MCP server/client | Tool exposure, discovery, schema and output validation, invocation and timeout | Local stdio process; synthetic fixtures only |
| RDFLib | Department/employee/policy facts queried through SPARQL for department questions | Synthetic RDF graph; no OWL reasoner |
| Evaluation | 20 tool-routing cases and 3 RAG retrieval cases | Synthetic, small dataset |

## Structured knowledge path

Department/team questions route to an RDFLib/SPARQL node. The node validates returned employee, department and policy fields before adding them to the answer context and attaches an `rdf:department:<slug>` source identifier. Unrecognized departments return no evidence. This is RDF/SPARQL querying over a small fixture graph, not OWL inference or a general ontology reasoner.

## Failure behavior

Invalid input terminates before retrieval. Chroma errors and empty/low-relevance retrieval route to MCP. MCP connection, timeout, protocol and malformed-output errors are classified without logging query contents, retried once, then handled through the deterministic local tool registry. Local-only mode remains available for offline evaluation. Missing evidence produces a no-evidence response rather than fabricated facts. Execution-limit violations terminate the graph.
