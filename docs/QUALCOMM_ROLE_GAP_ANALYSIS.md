# Qualcomm role alignment — Job ID 3099872

**Target:** Associate Agentic Application Developer, Qualcomm India, Bengaluru  
**Reviewed:** 28 December 2026  
**Basis:** Public job listing describing the 0–2 year role, responsibilities and required/preferred skills. Re-check the employer's careers page before applying because listings can change.

## Role summary

The listing describes an early-career engineer who implements LangGraph workflow phases, MCP tool wrappers, RAG ingestion/chunking, ontology entries, golden test cases and CI evaluation under guidance from senior engineers and domain experts. Required skills include Python, type annotations, pytest, graph-based agent frameworks, MCP/tool-serving patterns, vector databases/embeddings, Git and CI. Preferred areas include RAG/agent projects, OWL/RDF/SPARQL, OAuth REST integration, workflow orchestration, LLM evaluation and open-source contributions.

## Project-to-role mapping

| Job requirement | Evidence in this repository | Honest limitation |
|---|---|---|
| Python, functions/classes, type annotations, pytest | Typed state, typed helper interfaces, unit and integration tests | Tests must be executed on the final commit; code presence alone is not a test result |
| LangGraph nodes and edges | Validation, classification, tool and answer nodes; conditional routes and bounded retry/termination | Rule-based classifier and small synthetic workflow; not a production multi-agent platform |
| MCP wrappers and tool discovery | MCP stdio server exposing document, policy and ticket tools; client lists and calls discovered tools | Only synthetic in-process data; no enterprise source credentials or remote authenticated MCP deployment |
| Retry, auth and failure handling | Tool retry once, allowlist, input limits, bearer-auth API example and failure tests | Demo bearer token is not full OAuth 2.0 or production identity integration |
| RAG ingestion and chunking | TXT/Markdown/PDF extraction, overlapping chunks, local Sentence Transformers and ChromaDB | No scanned-PDF OCR; no benchmark comparing multiple embedding models; RAG module is not yet a graph node in the main workflow |
| OWL/RDF ontology work | RDF employee/department/policy triples and SPARQL queries | OWL concepts are documented; no OWL ontology file or reasoner; sample graph is not domain-expert validated |
| Golden datasets and evaluation | 20 labeled synthetic cases; tool accuracy, evidence-backed completion, failure rate, retrieval precision/recall functions | Dataset is small and synthetic; does not establish production model quality |
| CI and regression testing | GitHub Actions installs dependencies, runs Ruff/pytest and uploads reports | Final commit must show a successful Actions run before claiming CI passes |
| Technical documentation | Architecture, API, MCP, RAG, security, evaluation and interview guides | Does not demonstrate live discovery sessions or review cycles with domain experts |
| OAuth/workflow orchestration (preferred) | Bearer token concepts and bounded LangGraph execution | No Authorization Code/PKCE, client credentials, token validation, Temporal or Airflow |
| Open-source contribution (preferred) | Public project repository | Creating this repository alone is not evidence of accepted external open-source contributions |

## Risk-ranked gaps

1. **OAuth and authorization depth — high.** Replace the educational shared bearer token with an identity-provider integration, validate issuer/audience/signature/expiry, and enforce tool-specific scopes.
2. **Enterprise integrations — high.** Implement one approved, read-only connector using a test tenant or documented sandbox. Do not present the synthetic fixtures as a real integration.
3. **RAG-to-agent integration and retrieval benchmarking — medium/high.** Add a graph node that retrieves from Chroma, cite chunk/source IDs in the final result, and compare at least two local embedding models on a reviewed dataset.
4. **Ontology maturity — medium.** Add a versioned OWL ontology, constraints and a reasoner-based consistency check; document which facts belong in the graph versus RAG.
5. **Evaluation depth — medium.** Grow the golden dataset with domain-reviewed cases, adversarial examples and model-version regression tracking. Report metrics from an actual final-commit run.
6. **Collaboration evidence — medium.** Practice capturing an example workflow from a domain expert, documenting ambiguities and showing how review feedback changed the implementation.
7. **Production engineering — medium.** Add structured tracing, audit events, rate limits, tenant isolation, load tests and operational dashboards.

## Interview demonstration sequence

1. Explain the typed LangGraph state and draw the conditional path for invalid input, successful retrieval and tool failure.
2. Run the MCP client and show the discovery-before-invocation behavior.
3. Ingest a synthetic Markdown file and retrieve a chunk from Chroma using local embeddings.
4. Query the RDF graph with SPARQL and explain why a relationship belongs in a graph while long policy text belongs in RAG.
5. Run the 20-case evaluation and explain precision, recall, tool selection, completion and failure metrics.
6. Show a failing test or failure-injection case and explain whether the defect is in the agent, tool or fixture.

## Overall assessment

The project maps directly to a substantial portion of the role's implementation vocabulary and makes a useful interview demonstration. It does **not** prove production experience, full OAuth 2.0, real enterprise integration, domain-expert ontology review, or model-quality benchmarking. Present it as a deliberately scoped, deterministic reference implementation and be ready to explain the limitations above.
