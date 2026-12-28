"""RDF graph construction and SPARQL behavior tests."""
from app.knowledge_graph.graph import (
    build_enterprise_graph,
    employees_by_department,
    policies_for_department,
)


def test_employee_department_relationships_are_queryable() -> None:
    graph = build_enterprise_graph()
    assert employees_by_department(graph, "Engineering") == [
        {"employee": "Asha Rao", "department": "Engineering"}
    ]


def test_policy_relationship_is_queryable() -> None:
    graph = build_enterprise_graph()
    assert policies_for_department(graph, "IT Support") == ["Remote Work Policy"]


def test_graph_contains_rdf_triples() -> None:
    assert len(build_enterprise_graph()) >= 15
