"""Allowlisted synthetic enterprise tools used locally and by the MCP adapter.

All records in this module are fictional fixtures. No enterprise service is contacted.
"""
from __future__ import annotations

from typing import Any

DOCUMENTS: tuple[dict[str, str], ...] = (
    {
        "id": "DOC-001",
        "title": "Remote Work Standard",
        "text": (
            "Employees may work remotely up to two days per week with manager approval. "
            "Sensitive data must be accessed only through approved company devices."
        ),
    },
    {
        "id": "DOC-002",
        "title": "Expense Reimbursement Guide",
        "text": (
            "Employees should submit eligible business expenses within 30 calendar days "
            "with itemized receipts. Manager approval is required for expenses above "
            "the team threshold."
        ),
    },
    {
        "id": "DOC-003",
        "title": "Incident Response Playbook",
        "text": (
            "Report suspected security incidents immediately through the security "
            "response channel. Preserve relevant evidence and do not investigate "
            "beyond assigned access."
        ),
    },
)
POLICIES: tuple[dict[str, str], ...] = (
    {
        "id": "POL-001",
        "name": "Annual Leave Policy",
        "text": (
            "Annual leave requests should be submitted through the leave portal and "
            "approved by the employee's manager before leave begins."
        ),
    },
    {
        "id": "POL-002",
        "name": "Remote Work Policy",
        "text": (
            "Remote work is permitted up to two days weekly subject to manager "
            "approval and approved-device requirements."
        ),
    },
    {
        "id": "POL-003",
        "name": "Expense Policy",
        "text": (
            "Eligible expenses require itemized receipts and submission within "
            "30 calendar days."
        ),
    },
)
TICKETS: tuple[dict[str, str], ...] = (
    {
        "id": "TCK-1001",
        "title": "VPN connection fails",
        "text": (
            "User receives an authentication error when connecting to the corporate "
            "VPN. Suggested check: verify account status and approved MFA enrollment."
        ),
        "status": "open",
    },
    {
        "id": "TCK-1002",
        "title": "Laptop battery drain",
        "text": (
            "Laptop battery drains rapidly after a recent update. Suggested action: "
            "collect diagnostics and route to endpoint support."
        ),
        "status": "resolved",
    },
    {
        "id": "TCK-1003",
        "title": "Expense portal access",
        "text": (
            "Employee cannot open the expense portal. Suggested check: confirm "
            "assigned application access and browser compatibility."
        ),
        "status": "open",
    },
)


def _search(
    records: tuple[dict[str, str], ...],
    query: str,
    *,
    limit: int = 5,
) -> list[dict[str, str]]:
    """Simple deterministic token-overlap search over synthetic records."""
    if not isinstance(query, str) or not query.strip() or len(query) > 2000:
        raise ValueError("query must contain 1 to 2000 characters")
    if not 1 <= limit <= 10:
        raise ValueError("limit must be between 1 and 10")
    terms = {term.lower() for term in query.split() if len(term) > 2}
    if not terms:
        return []
    ranked: list[tuple[int, dict[str, str]]] = []
    for record in records:
        haystack = " ".join(record.values()).lower()
        score = sum(term in haystack for term in terms)
        if score:
            ranked.append((score, record))
    ranked.sort(key=lambda item: (-item[0], item[1]["id"]))
    return [dict(record) for _, record in ranked[:limit]]


def search_enterprise_documents(query: str, limit: int = 5) -> list[dict[str, str]]:
    """Search fictional enterprise documents."""
    return _search(DOCUMENTS, query, limit=limit)


def retrieve_employee_policy(query: str, limit: int = 5) -> list[dict[str, str]]:
    """Retrieve fictional employee policy records."""
    return _search(POLICIES, query, limit=limit)


def search_support_tickets(query: str, limit: int = 5) -> list[dict[str, str]]:
    """Search fictional support tickets."""
    return _search(TICKETS, query, limit=limit)


TOOL_REGISTRY: dict[str, Any] = {
    "search_enterprise_documents": search_enterprise_documents,
    "retrieve_employee_policy": retrieve_employee_policy,
    "search_support_tickets": search_support_tickets,
}
