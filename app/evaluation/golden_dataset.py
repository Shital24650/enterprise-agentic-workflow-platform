"""Twenty labeled synthetic examples for routing and task evaluation."""
GOLDEN_CASES: list[dict[str, str]] = [
    {
        "query": "Find the remote work policy",
        "expected_tool": "retrieve_employee_policy",
        "expected_source": "POL-002",
    },
    {
        "query": "How do I request annual leave?",
        "expected_tool": "retrieve_employee_policy",
        "expected_source": "POL-001",
    },
    {
        "query": "What is the expense reimbursement policy?",
        "expected_tool": "retrieve_employee_policy",
        "expected_source": "POL-003",
    },
    {
        "query": "Can I work from home two days?",
        "expected_tool": "retrieve_employee_policy",
        "expected_source": "POL-002",
    },
    {
        "query": "Tell me the leave policy approval process",
        "expected_tool": "retrieve_employee_policy",
        "expected_source": "POL-001",
    },
    {
        "query": "What are the rules for expense receipts?",
        "expected_tool": "retrieve_employee_policy",
        "expected_source": "POL-003",
    },
    {
        "query": "Search ticket for VPN connection failure",
        "expected_tool": "search_support_tickets",
        "expected_source": "TCK-1001",
    },
    {
        "query": "Find laptop battery drain support ticket",
        "expected_tool": "search_support_tickets",
        "expected_source": "TCK-1002",
    },
    {
        "query": "Find support ticket for expense portal access",
        "expected_tool": "search_support_tickets",
        "expected_source": "TCK-1003",
    },
    {
        "query": "Why does VPN authentication show an error?",
        "expected_tool": "search_support_tickets",
        "expected_source": "TCK-1001",
    },
    {
        "query": "Find support ticket about laptop update",
        "expected_tool": "search_support_tickets",
        "expected_source": "TCK-1002",
    },
    {
        "query": "Search IT ticket about portal access",
        "expected_tool": "search_support_tickets",
        "expected_source": "TCK-1003",
    },
    {
        "query": "Find the security incident response playbook",
        "expected_tool": "search_enterprise_documents",
        "expected_source": "DOC-003",
    },
    {
        "query": "Search document about sensitive data access",
        "expected_tool": "search_enterprise_documents",
        "expected_source": "DOC-001",
    },
    {
        "query": "Find the incident response procedure document",
        "expected_tool": "search_enterprise_documents",
        "expected_source": "DOC-003",
    },
    {
        "query": "Search document for business expense receipts",
        "expected_tool": "search_enterprise_documents",
        "expected_source": "DOC-002",
    },
    {
        "query": "What does the security playbook say?",
        "expected_tool": "search_enterprise_documents",
        "expected_source": "DOC-003",
    },
    {
        "query": "Find company remote work standard document",
        "expected_tool": "search_enterprise_documents",
        "expected_source": "DOC-001",
    },
    {
        "query": "Locate the expense reimbursement guide",
        "expected_tool": "search_enterprise_documents",
        "expected_source": "DOC-002",
    },
    {
        "query": "Show employee leave rules",
        "expected_tool": "retrieve_employee_policy",
        "expected_source": "POL-001",
    },
]
