# Example execution logs

The following is a **representative output shape**, not a captured run transcript or claim of measured production behavior. IDs and fixture names are synthetic.

## Workflow request

Input: `What is the remote work policy?`

Expected route:
- Intent: `policy_lookup`
- Tool: `retrieve_employee_policy`
- Evidence: `POL-002`
- Provider: `deterministic_mock`
- Status: `completed`

The answer includes the matched policy fixture text as evidence.

## No evidence

Input: `Tell me about a fictional moon colony`

Expected behavior: the tool returns no matching records and the mock provider states that supporting context was not found. It does not fabricate a company policy.

## Tool failure

When a tool adapter raises an exception, the graph records a sanitized error category and retries once. A second failure terminates with a failure status; the workflow does not silently claim task completion.
