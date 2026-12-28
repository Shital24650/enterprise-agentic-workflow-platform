"""Synthetic enterprise RDF graph and SPARQL query helpers."""
from __future__ import annotations

from rdflib import Graph, Literal, Namespace, RDF, URIRef
from rdflib.namespace import FOAF, RDFS, XSD

EX = Namespace("https://example.org/enterprise/")
ORG = Namespace("https://example.org/enterprise/ontology/")


def build_enterprise_graph() -> Graph:
    """Build a small RDF graph containing fictional employees, teams and policies."""
    graph = Graph()
    graph.bind("ex", EX)
    graph.bind("org", ORG)
    graph.bind("foaf", FOAF)

    employees = [
        ("emp-001", "Asha Rao", "engineering"),
        ("emp-002", "Dev Mehta", "support"),
        ("emp-003", "Mira Shah", "people-operations"),
    ]
    departments = {
        "engineering": "Engineering",
        "support": "IT Support",
        "people-operations": "People Operations",
    }
    for slug, label in departments.items():
        department = EX[f"department/{slug}"]
        graph.add((department, RDF.type, ORG.Department))
        graph.add((department, RDFS.label, Literal(label)))
    for employee_id, name, department_slug in employees:
        employee = EX[f"employee/{employee_id}"]
        department = EX[f"department/{department_slug}"]
        graph.add((employee, RDF.type, ORG.Employee))
        graph.add((employee, FOAF.name, Literal(name)))
        graph.add((employee, ORG.memberOf, department))
    policy = EX["policy/remote-work"]
    graph.add((policy, RDF.type, ORG.Policy))
    graph.add((policy, RDFS.label, Literal("Remote Work Policy")))
    graph.add((EX["department/engineering"], ORG.governedBy, policy))
    graph.add((EX["department/support"], ORG.governedBy, policy))
    graph.add((policy, ORG.maxRemoteDaysPerWeek, Literal(2, datatype=XSD.integer)))
    return graph


def employees_by_department(graph: Graph, department_name: str) -> list[dict[str, str]]:
    """Return employees belonging to a department label using SPARQL."""
    query = """
    PREFIX ex: <https://example.org/enterprise/>
    PREFIX org: <https://example.org/enterprise/ontology/>
    PREFIX foaf: <http://xmlns.com/foaf/0.1/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?employeeName ?departmentLabel
    WHERE {
      ?employee a org:Employee ;
                foaf:name ?employeeName ;
                org:memberOf ?department .
      ?department rdfs:label ?departmentLabel .
      FILTER(LCASE(STR(?departmentLabel)) = LCASE(?target))
    }
    """
    rows = graph.query(query, initBindings={"target": Literal(department_name)})
    return [
        {"employee": str(row.employeeName), "department": str(row.departmentLabel)}
        for row in rows
    ]


def policies_for_department(graph: Graph, department_name: str) -> list[str]:
    """Find policy labels governing a named department."""
    query = """
    PREFIX ex: <https://example.org/enterprise/>
    PREFIX org: <https://example.org/enterprise/ontology/>
    PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
    SELECT ?policyName
    WHERE {
      ?department rdfs:label ?departmentName ;
                  org:governedBy ?policy .
      ?policy rdfs:label ?policyName .
      FILTER(LCASE(STR(?departmentName)) = LCASE(?target))
    }
    """
    rows = graph.query(query, initBindings={"target": Literal(department_name)})
    return [str(row.policyName) for row in rows]
