"""Integration tests for RDF/SPARQL facts routed through LangGraph."""
from rdflib import Graph

from app.agents import nodes
from app.agents.graph import run_workflow


def test_department_question_uses_validated_rdf_sparql_facts() -> None:
    result = run_workflow("Who works in the Engineering department?")
    assert result["status"] == "completed"
    assert result["intent"] == "ontology_lookup"
    assert result["selected_tool"] == "rdf_sparql_lookup"
    assert result["result"]["execution_mode"] == "rdf_sparql"
    assert result["sources"] == ["rdf:department:engineering"]
    assert "Asha Rao" in result["context"]
    assert "Engineering" in result["context"]


def test_unknown_department_returns_no_fabricated_facts() -> None:
    result = run_workflow("Who works in the Legal department?")
    assert result["status"] == "completed_without_evidence"
    assert result["sources"] == []
    assert result["result"]["execution_mode"] == "rdf_sparql"


def test_empty_ontology_fails_closed(monkeypatch) -> None:
    monkeypatch.setattr(nodes, "build_enterprise_graph", Graph)
    result = run_workflow("Who works in the Engineering department?")
    assert result["status"] == "ontology_error"
    assert any("ontology lookup failed" in error for error in result["errors"])


def test_malformed_ontology_facts_are_rejected(monkeypatch) -> None:
    monkeypatch.setattr(nodes, "employees_by_department", lambda graph, label: [{"employee": ""}])
    result = run_workflow("Who works in the Engineering department?")
    assert result["status"] == "ontology_error"
    assert any("ontology lookup failed" in error for error in result["errors"])
