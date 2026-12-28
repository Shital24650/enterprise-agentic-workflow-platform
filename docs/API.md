# API guide

## Install and run

```bash
python -m pip install -e ".[dev]"
cp .env.example .env
```

For demo authentication, set a private `DEMO_BEARER_TOKEN` in `.env`. There is intentionally no default working token; the API returns 503 if demo auth is selected without a configured secret. Then start:

```bash
uvicorn app.main:app --reload
```

## Health

`GET /health` is public and returns a simple process health response.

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
