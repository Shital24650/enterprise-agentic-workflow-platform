# Security model and OAuth 2.0 concepts

## Demo authentication

The API protects `POST /api/v1/workflow` with an HTTP bearer token. The expected token is loaded from `DEMO_BEARER_TOKEN` through Pydantic Settings and compared with `hmac.compare_digest`. Configure a random local value in an untracked `.env` file before using the API.

```bash
export DEMO_BEARER_TOKEN="replace-with-a-long-random-local-secret"
uvicorn app.main:app --reload
```

This is an educational shared-token example, **not OAuth 2.0** and not production identity. It has no user login, refresh tokens, issuer validation, audience validation, token expiry, key rotation, or authorization server.

## OAuth 2.0 concepts for a production extension

A real deployment should use an established identity provider and Authorization Code flow with PKCE for interactive clients, or Client Credentials for service-to-service access where appropriate. Validate token signature, issuer, audience, expiry and scopes. Map least-privilege scopes to individual MCP tools (for example, document:read, policy:read, ticket:read). Never trust a client-supplied role or tenant ID.

## Other controls

- Pydantic validates request length and shape.
- Tool names are selected from fixed allowlists; user input is never executed as code or shell.
- Secrets are loaded from environment configuration and must not be committed.
- Synthetic fixture records contain no real employee information.
- Add rate limiting, audit trails, tenant-aware retrieval ACLs, secret rotation, TLS, and monitoring before any real deployment.
