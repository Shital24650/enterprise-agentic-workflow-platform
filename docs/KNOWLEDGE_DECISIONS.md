# Knowledge placement decisions: ontology, RAG index or prompt

A reliable enterprise assistant should not put every fact in the same storage layer. The choice depends on the fact's structure, change frequency, query pattern and governance requirements.

| Information | Preferred location | Reason |
|---|---|---|
| Employee belongs to a department | RDF/OWL ontology | Stable entity relationship; supports graph traversal and consistency checks |
| Department is governed by a named policy | RDF/OWL ontology | Explicit relationship between typed entities |
| Full text of a policy or runbook | RAG index | Long-form language; semantic retrieval is useful |
| A policy clause or procedure passage | RAG chunk with source metadata | Needs exact source traceability and contextual retrieval |
| Current user request or temporary task constraints | Prompt/workflow state | Request-scoped context; should not become persistent enterprise knowledge |
| Response style or output schema | Prompt/system configuration | Behavioral instruction, not a fact about the enterprise |
| Unverified claim or ambiguous relationship | Review queue / unresolved note | Must not be asserted as authoritative knowledge |

## Decision checklist

1. Is it a typed entity or relationship that users need to traverse? Prefer ontology/graph.
2. Is it explanatory prose, a procedure, or a policy passage that needs semantic search? Prefer RAG.
3. Is it temporary task context or a formatting instruction? Keep it in workflow state or prompt.
4. Does it have an owner, source, effective date, access policy and review status? Record those before indexing.
5. Is the fact ambiguous or disputed? Flag it for domain-expert review instead of silently resolving it.

This repository demonstrates the graph and RAG mechanics on synthetic fixtures. The table is a design guide, not a claim that domain experts have validated these fictional records.
