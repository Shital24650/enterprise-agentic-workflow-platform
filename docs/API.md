# API guide

Start the development server:

```bash
cp .env.example .env
# Set a private DEMO_BEARER_TOKEN in .env before exposing the service.
uvicorn app.main:app --reload
```

## Health

`GET /health` is public and returns a simple process health response.

## Run a workflow

`POST /api/v1/workflow` requires an HTTP bearer token.

Request:

```json
{"query": "What is the remote work policy?"}
```

Example curl:

```bash
curl -X POST http://127.0.0.1:8000/api/v1/workflow \
  -H "Authorization: Bearer $DEMO_BEARER_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"query":"What is the remote work policy?"}'
```

The response includes a request ID, intent, selected tool, answer, evidence source IDs, provider mode and status. The result is generated from synthetic fixture data. FastAPI also exposes interactive OpenAPI documentation at `/docs` while the development server is running.

The shared bearer-token example is educational only. See [SECURITY.md](SECURITY.md) for OAuth 2.0 concepts and production hardening requirements.
