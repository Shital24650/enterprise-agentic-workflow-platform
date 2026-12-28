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
    Match -->|no or RAG error| LocalTools[Allowlisted local synthetic tools]
    Classify -->|ticket intent or evaluation bypass| LocalTools
    Context --> LLM[Deterministic mock or optional Gemini]
    LocalTools --> LLM
    LLM --> Result[Structured result + source IDs]
```

For document and policy intents, the graph calls `RAGPipeline.search(query, top_k=4)`. It filters returned chunks using a fixed demo cosine-distance threshold of 0.70, passes accepted chunk text and IDs into workflow state, and supplies that context to the answer node. Empty, irrelevant or failed retrieval falls back to the synthetic document/policy tool. Ticket intents route directly to the ticket tool. The golden tool-routing evaluation explicitly disables RAG so its results do not depend on a developer's persistent local Chroma collection.

## MCP boundary

The stdio MCP server exposes document, employee-policy and support-ticket tools. The MCP client starts that server, initializes a session, discovers tools, validates the requested name and input schema, and calls the selected tool with a hard timeout. This MCP round trip is tested independently; the LangGraph fallback currently calls the same local synthetic tool functions directly rather than spawning an MCP subprocess per graph request.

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

## Structured knowledge path\n\nDepartment/team questions route to an RDFLib/SPARQL node. The node validates returned employee, department and policy fields before adding them to the answer context and attaches an `rdf:department:<slug>` source identifier. Unrecognized departments return no evidence. This is RDF/SPARQL querying over a small fixture graph, not OWL inference or a general ontology reasoner.\n\n## Failure behavior

Invalid input terminates before retrieval. Chroma errors and empty/low-relevance retrieval fall back to the fixed synthetic tool registry. Tool adapter exceptions are recorded and retried once. MCP startup/discovery/invocation has a hard client timeout. Missing evidence produces a no-evidence response rather than fabricated facts. Execution-limit violations terminate the graph.
