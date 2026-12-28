# Associate Agentic Application Developer — interview preparation

These questions explain the implementation and its boundaries. Be candid: this is a deterministic educational reference application using fictional enterprise fixtures, not a production deployment.

## 1. What is an agentic workflow?

An agentic workflow combines shared state, routing, tool execution and control flow to complete a task. This project uses LangGraph with typed state, validation, intent classification, Chroma retrieval, a synthetic-tool fallback, response generation and terminal error paths.

## 2. Why LangGraph instead of a single prompt chain?

The graph makes transitions and failure paths explicit. Conditional edges route invalid requests to termination, document/policy requests through RAG, empty or failed retrieval to an allowlisted tool, and tool errors to a bounded retry. The graph also enforces a maximum step count.

## 3. What is MCP?

The Model Context Protocol standardizes how an AI application discovers and calls tools exposed by a server. This project provides a stdio MCP server with document, employee-policy and ticket tools. The client starts the server, initializes a session, discovers tools, validates the requested tool and its query schema, then invokes it with a hard timeout. All records are fictional.

## 4. How do you prevent unsafe tool execution?

Tool names are allowlisted; query strings are validated and length-limited; user input is never interpreted as code, shell commands or arbitrary paths. The MCP client checks the discovered input schema and wraps startup/discovery/invocation in a timeout. A production implementation would add identity-bound scopes, audit logs, quotas, tenant-aware authorization and authenticated remote transport.

## 5. Explain the RAG-to-agent integration.

For document and policy intents, the graph calls a Chroma-backed `RAGPipeline.search` node. It rejects results over the demo cosine-distance threshold, passes chunk text and source IDs into workflow state, and gives that context to the answer node. If there are no relevant chunks or retrieval fails, the graph falls back to the synthetic policy/document tool. Ticket queries use the ticket tool directly.

## 6. Why use local embeddings?

Sentence Transformers provides local embeddings without a hosted embedding API. Install the optional extra with `pip install -e ".[embeddings]"`; model weights may download once and then run locally. CI uses deterministic injected test vectors to avoid downloading model weights or requiring paid credits. The token-hash test embedding is a test fixture, not a quality substitute for a semantic model.

## 7. What is RDF and why use RDFLib?

RDF represents facts as subject-predicate-object triples. RDFLib constructs employee/department/policy relationships and executes SPARQL queries. OWL can add richer ontology axioms and reasoning. This project has basic RDF/SPARQL examples; it does not yet have a validated OWL ontology or reasoner, and graph traversal is not fused into the main agent workflow.

## 8. How do retries and timeouts work?

The LangGraph tool node records failures and retries at most once. The graph enforces a maximum step count. The MCP client wraps server startup, initialization, discovery and invocation in a hard timeout. Exhausted failures terminate with a visible failure status instead of claiming success.

## 9. How are you evaluating the agent?

The 20-case synthetic golden dataset labels the expected local tool and evidence ID. CI measures tool-selection accuracy, task completion and failure rate. A separate Chroma integration test evaluates three labeled document queries and computes precision and recall. These are controlled fixture regressions, not a production-quality benchmark or a comparison of real embedding models.

## 10. How is authentication handled?

There are two modes. Demo mode uses a configured bearer token, constant-time comparison and fails closed if no token is configured. OAuth mode is a minimal Authorization Code client using PKCE S256, signed state, code exchange, an HttpOnly cookie and provider userinfo checks. CI mocks the provider. This is not an authorization server and does not yet implement refresh-token rotation, provider revocation, JWT signature validation or fine-grained scopes.

## 11. How would you scale this design?

Use a managed or replicated vector store with tenant and document ACL filters, deploy MCP servers with authenticated transport, add persistent LangGraph checkpoints and queues for long-running jobs, and instrument traces, latency and tool outcomes. Add load tests, audit trails, rate limits, secret rotation and failure injection before production rollout.

## 12. What are the current limitations?

The classifier is deterministic and rule-based. Enterprise data, MCP tools and tickets are synthetic. RAG is integrated into the graph, but CI tests use deterministic vectors rather than the configured Sentence Transformer model. The RDF graph is not queried by the main agent. OAuth needs a real provider configuration and production hardening. The golden datasets are small and have not been reviewed by domain experts. No production deployment is claimed.
