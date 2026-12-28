# Verified architecture

## Request path

```mermaid
flowchart TD
    Client[API client] --> Auth{AUTH_MODE}
    Auth -->|demo| Bearer[Constant-time bearer check]
    Auth -->|oauth| OAuth[OAuth PKCE session + userinfo verification]
    Bearer --> Validate[Pydantic validation]
    OAuth --> Validate
    Validate --> Graph[LangGraph typed state]
    Graph --> Classify[Intent classifier]
    Classify --> RAG[Chroma RAG retrieval node]
    RAG --> Match{Relevant chunks?}
    Match -->|yes| Context[Retrieved source context]
    Match -->|no or RAG error| LocalTools[Allowlisted local synthetic tools]
    Classify -->|ticket intent| LocalTools
    Context --> LLM[Deterministic mock or optional Gemini]
    LocalTools --> LLM
    LLM --> Result[Structured result + source IDs]
```

The graph now calls the `RAGPipeline.search` method for document and policy intents. It filters returned chunks by a configurable-in-code cosine-distance ceiling (currently 0.70), passes accepted chunk text and IDs into the response node, and falls back to the synthetic tool registry when no relevant chunk is available or retrieval fails. Ticket intents use the ticket fixture tool directly.

## MCP boundary

The stdio MCP server exposes document, employee-policy and support-ticket tools. The MCP client starts that server, initializes a session, discovers tools, validates the requested name and input schema, and calls the selected tool with a hard timeout. This MCP round trip is tested independently; the LangGraph fallback currently calls the same local synthetic tool functions directly rather than spawning an MCP subprocess per graph request.

## Components and implementation boundaries

| Component | Responsibility | Boundary |
|---|---|---|
| FastAPI | Request validation and HTTP boundary | Local API; no deployment claimed |
| Auth | Demo bearer or OAuth Authorization Code + PKCE client | OAuth requires a user-configured provider; not an authorization server |
| LangGraph | State transitions, RAG-first routing, fallback, retry and termination | Rule-based classifier |
| ChromaDB | Persistent local vector collection | Local filesystem; no tenant ACL |
| Sentence Transformers | Local embeddings | First use may download model weights |
| MCP server/client | Tool exposure, discovery and invocation over stdio | Synthetic fixtures only |
| RDFLib | Entity relationships and SPARQL | Not yet queried from graph workflow |
| Evaluation | 20 tool-routing cases and RAG retrieval metric tests | Synthetic, small dataset |

## Failure behavior

Invalid input terminates before retrieval. Chroma errors and empty/low-relevance retrieval fall back to the fixed synthetic tool registry. Tool adapter exceptions are recorded and retried once. Exhausted errors and execution-limit violations terminate with a failure status. Missing evidence produces a no-evidence response rather than fabricated facts.
