# Qualcomm role alignment — Job ID 3099872

**Target:** Associate Agentic Application Developer, Qualcomm India, Bengaluru  
**Reviewed:** 28 December 2026  
**Role source:** [Qualcomm Associate Agentic Application Developer listing](https://in.linkedin.com/jobs/view/associate-agentic-application-developer-at-qualcomm-4497197975). Verify current availability and wording on Qualcomm Careers before applying.

## Role summary

The listing describes an early-career engineer who implements LangGraph workflow phases, MCP tool wrappers, RAG ingestion/chunking, ontology entries, golden test cases and CI evaluation under senior engineer and domain expert guidance. Required skills include Python, type annotations, pytest, graph-based agent frameworks, MCP/tool-serving patterns, vector databases/embeddings, Git and CI. Preferred areas include RAG/agent projects, OWL/RDF/SPARQL, OAuth REST integration, workflow orchestration, LLM evaluation and open-source contributions.

## Project-to-role mapping

| Job requirement | Evidence in this repository | Assessment and boundary |
|---|---|---|
| Python, classes, type annotations, pytest | Typed workflow state, Python modules, unit/integration tests | Strong project evidence; no claim of production tenure |
| LangGraph nodes and edges | Validation, classification, Chroma retrieval, fallback tools, answer generation, conditional routing, bounded retries and execution limits | Strong; rule-based intent classifier and small reference workflow |
| MCP wrappers and tool discovery | MCP stdio server, three tools, client discovery, schema validation, allowlist and timeout tests | Strong protocol demonstration; synthetic fixtures only, not real enterprise connectors |
| Retry, authentication and failure handling | Bounded tool retry, MCP timeout, query validation, OAuth state/PKCE checks, provider userinfo validation | Strong foundation; provider not configured, no fine-grained MCP scopes |
| RAG ingestion and chunking | TXT/Markdown/PDF extraction, overlap chunking, Chroma retrieval, RAG graph node and source propagation | Strong end-to-end code path; Sentence Transformer is optional extra and not used in CI tests |
| Embedding model comparisons | Local Sentence Transformer integration point and deterministic token-hash test vectors | Gap: no comparison of multiple production embedding models or reviewed benchmark |
| OWL/RDF ontology work | RDF employee/department/policy triples and SPARQL helpers | Partial: OWL is documented; no OWL ontology/reasoner, and RDF graph is not queried from the main agent graph |
| Golden datasets and evaluation | 20 synthetic tool cases, tool-selection/completion/failure metrics, 3 labeled Chroma retrieval cases with precision/recall | Good regression foundation; small synthetic data, no domain-expert review |
| CI and regression testing | GitHub Actions [run #166](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52237628048): Ruff passed; 60/60 tests passed on Python 3.11.18 and 3.14.11; 87% coverage on both | Strong project evidence; the 20-case and 3-query evaluation scores are synthetic fixture metrics, not production quality |
| Workflow decision documentation | Knowledge placement guide explains ontology vs RAG vs prompt | Useful design evidence; not validated in a real discovery session |
| OAuth (preferred) | Authorization Code client with PKCE S256, signed state, code exchange, HttpOnly cookie and userinfo checks | Partial: minimal OAuth client, no real provider, refresh/revocation, JWT validation or scopes |
| Workflow orchestration (preferred) | LangGraph execution and bounded transitions | Partial: no Temporal/Airflow |
| Collaboration with domain experts | Interview/documentation material and synthetic examples | Not demonstrated by repository; requires real review evidence |
| Open-source AI contributions | Public repository with reproducible code and CI | A public personal repository is not proof of accepted external open-source contributions |

## Remaining gaps, prioritized

1. **Real enterprise data source:** implement one read-only MCP connector against an approved sandbox or documented test API. Keep tenant and permission boundaries explicit.
2. **OAuth hardening:** configure a real identity provider, validate provider-specific issuer/audience and scopes, add refresh/revocation handling, and test the actual provider flow. Current CI mocks provider responses.
3. **Embedding comparisons:** install `.[embeddings]`, compare at least two local models on a reviewed dataset, and tune the relevance threshold using measured retrieval quality.
4. **Ontology maturity:** add a versioned OWL ontology, constraints and a reasoner-based consistency check. Add domain expert review.
5. **Evaluation depth:** expand beyond 20 tool examples and 3 RAG fixtures; add adversarial, ambiguous, stale-document and access-control cases. Review golden labels with domain experts.
6. **RDF integration:** add a graph retrieval node only where relationships improve the answer; cite the triples/source graph and test conflicts with RAG evidence.
7. **Collaboration evidence:** capture a real workflow discovery, unresolved questions, peer feedback and resulting implementation changes.
8. **Production operations:** add tracing, audit events, rate limiting, tenant isolation, secret rotation, load tests, alerting and deployment evidence.

## Interview demonstration sequence

1. Explain typed state and draw the path for invalid input, successful Chroma retrieval, empty-index fallback and tool failure.
2. Run the MCP stdio client and show discovery, schema validation and invocation.
3. Ingest a synthetic Markdown file, retrieve it from Chroma and show the resulting source ID in the LangGraph answer.
4. Query the RDF graph with SPARQL and explain why structured relationships belong in a graph while long policy text belongs in RAG.
5. Run the 20-case tool evaluation and 3-case RAG retrieval regression; explain what the synthetic metrics do and do not prove.
6. Demonstrate OAuth PKCE with mocked provider responses, then explain what still needs to be configured for a real identity provider.

## Overall assessment

This is now a credible, testable portfolio demonstration of the role's core implementation patterns. It is not a production enterprise platform. It does not prove real enterprise integration, provider-backed OAuth deployment, model comparison, domain-expert validation, Temporal/Airflow experience or accepted external open-source contributions. Present it as a deterministic reference implementation and be ready to explain these boundaries.


## Verified project test evidence

GitHub Actions [run #166](https://github.com/Shital24650/enterprise-agentic-workflow-platform/actions/runs/52237628048) completed successfully on Python 3.11.18 and 3.14.11. Each matrix job passed Ruff and all 60 pytest cases with zero failures and zero skipped tests; line coverage was 87% in both jobs. The 20-case synthetic agent evaluation reported tool selection 1.00, task completion 1.00 and failure 0.00. The three-query deterministic Chroma fixture reported precision and recall of 1.00. These are controlled test-fixture metrics, not production model-quality measurements.
