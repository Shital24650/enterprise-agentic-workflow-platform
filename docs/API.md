# API guide

## Install and run

```bash
python -m pip install -e ".[dev]"
cp .env.example .env
```

For demo authentication, set a private `DEMO_BEARER_TOKEN` in `.env`. There is intentionally no default working token; the API returns 503 if demo auth is selected without a configured secret. For OAuth mode, configure the provider client and state secrets instead. Then start:

```bash
uvicorn app.main:app --reload
```

## Operational endpoints

| Endpoint | Purpose | Behavior |
|---|---|---|
| `GET /health` | Liveness | Public process check; does not initialize Chroma or other dependencies. |
| `GET /ready` | Readiness | Opens/queries the local Chroma store; returns 503 if the dependency check fails. An empty index is a valid ready state. |
| `GET /metrics` | Operational metrics | Returns JSON counters and bounded latency aggregates for HTTP requests and traced operations. |

The metrics registry is process-local and resets on restart. Metric names/label keys are allowlisted, dynamic label values are normalized and the registry caps series cardinality. It is not a Prometheus exposition endpoint, does not aggregate across workers and is not a substitute for a shared metrics backend. Do not use request IDs, trace IDs, user prompts or identity values as metric labels. The endpoint is unauthenticated; restrict it to trusted networks or block it at the reverse proxy when exposing the service remotely.

## Request correlation

The middleware accepts a valid `X-Request-ID` header or generates one when it is absent/invalid. It returns the request ID in the `X-Request-ID` response header and includes it in the workflow response body. Each request also receives an `X-Trace-ID` response header. JSON logs correlate HTTP completion with LangGraph workflow/node spans and nested RAG/MCP spans using those identifiers.

The implementation records span start/end, duration and success/error outcomes across LangGraph, RAG, MCP client/server, RDF/SPARQL and OAuth operations. The MCP subprocess inherits request/trace/parent-span identifiers for correlated structured logs. Optional OTLP/HTTP export is available with `pip install -e ".[observability]"`, `OTEL_ENABLED=true`, and `OTEL_OTLP_ENDPOINT` (for example `http://localhost:4318/v1/traces`). It is disabled by default and exporter initialization failure does not stop the API. User prompts, document contents, OAuth codes and bearer tokens are not span attributes.

## Run a workflow in demo mode

`POST /api/v1/workflow` requires an HTTP bearer token when `AUTH_MODE=demo`.

Request:

```json
{"query": "What is the remote work policy?"}
```

Example:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/workflow \
  -H "Authorization: Bearer $DEMO_BEARER_TOKEN" \
  -H "Content-Type: application/json" \
  -H "X-Request-ID: example-request-001" \
  -d '{"query":"What is the remote work policy?"}'
```

The response includes a request ID, intent, selected retrieval/tool path, answer, evidence source IDs, provider mode and status. The result is generated from synthetic fixture data. FastAPI exposes OpenAPI documentation at `/docs`.

## OAuth 2.0 Authorization Code + PKCE

Set `AUTH_MODE=oauth` and configure the provider variables in `.env`. Register the exact `OAUTH_REDIRECT_URI` with that provider.

- `GET /oauth/authorize`: starts Authorization Code flow with PKCE S256.
- `GET /oauth/callback`: validates state, exchanges the code, validates userinfo and sets an HttpOnly access-token cookie.
- `GET /oauth/session`: returns the provider-verified subject.
- `POST /oauth/logout`: clears the local session cookie.

CI tests use mocked provider endpoints. No real identity provider or credentials are configured by this repository. See [SECURITY.md](SECURITY.md) for setup and limitations.
