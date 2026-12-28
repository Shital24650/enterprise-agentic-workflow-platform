# RDF knowledge graph

The knowledge graph is built with RDFLib and synthetic data. It represents fictional employees, departments, membership relationships, policies, department governance, and a policy property describing the maximum number of remote days.

## RDF model

RDF represents facts as subject–predicate–object triples. For example:

```turtle
@prefix ex: <https://example.org/enterprise/> .
@prefix org: <https://example.org/enterprise/ontology/> .
@prefix foaf: <http://xmlns.com/foaf/0.1/> .

ex:employee/emp-001 a org:Employee ;
    foaf:name "Asha Rao" ;
    org:memberOf ex:department/engineering .
```

Run `build_enterprise_graph()` to construct the in-memory graph. The helper functions execute SPARQL SELECT queries to find employees by department and policies governing a department.

## How OWL extends RDF

OWL (Web Ontology Language) builds on RDF/RDFS to describe richer domain semantics. It supports class and property axioms, equivalent and disjoint classes, property characteristics, cardinality restrictions, and logical entailments. RDF triples store the graph facts; OWL axioms can let a reasoner infer additional facts or detect inconsistencies. This demo constructs RDF triples and uses SPARQL; it does **not** run an OWL reasoner or claim ontology inference.
