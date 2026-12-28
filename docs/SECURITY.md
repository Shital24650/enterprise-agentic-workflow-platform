# Security and OAuth 2.0 implementation

## Authentication modes

The API supports two explicitly selected modes:

- `AUTH_MODE=demo` (default): an educational shared bearer token from `DEMO_BEARER_TOKEN`, compared using `hmac.compare_digest`.
- `AUTH_MODE=oauth`: an OAuth 2.0 Authorization Code client using PKCE with S256. It is not an authorization server and requires an existing identity provider.

## Configure OAuth

Set the following in a private, untracked `.env` file. The demo bearer secret has no working default; set a long random value before using `AUTH_MODE=demo`.

```dotenv
AUTH_MODE=oauth
OAUTH_CLIENT_ID=your-provider-client-id
OAUTH_CLIENT_SECRET= # leave empty for a public PKCE client
OAUTH_AUTHORIZATION_URL=https://identity.example/authorize
OAUTH_TOKEN_URL=https://identity.example/token
OAUTH_USERINFO_URL=https://identity.example/userinfo
OAUTH_REDIRECT_URI=http://127.0.0.1:8000/oauth/callback
OAUTH_SCOPE=profile
OAUTH_STATE_SECRET=generate-a-long-random-secret
OAUTH_COOKIE_SECURE=true
OAUTH_TIMEOUT_SECONDS=10
```

Register the exact redirect URI with the identity provider. For local HTTP development, use `OAUTH_COOKIE_SECURE=false`; use HTTPS and `OAUTH_COOKIE_SECURE=true` outside localhost. `OAUTH_SCOPE` must match the scopes documented by your provider. This example treats the configured userinfo endpoint as a provider-specific OAuth resource endpoint; it does not implement OpenID Connect ID-token validation. The state-signing secret must be long, random and private. For a confidential client, supply its secret; the token exchange uses HTTP Basic client authentication. For a public client, leave the secret empty and send the client ID in the form body.

## Flow and endpoints

1. `GET /oauth/authorize` creates random state and a PKCE verifier/challenge, stores a signed HttpOnly short-lived state cookie, and redirects to the provider using `code_challenge_method=S256`.
2. The provider redirects to `GET /oauth/callback`.
3. The callback validates the signed state cookie and state parameter, exchanges the one-time code with the original verifier, then validates the access token by calling the configured userinfo endpoint.
4. The access token is stored in an HttpOnly, SameSite=Lax cookie. It is not returned in the callback JSON.
5. When `AUTH_MODE=oauth`, the workflow API verifies the cookie's token against the userinfo endpoint on each request. `GET /oauth/session` returns the verified subject. `POST /oauth/logout` clears the local cookie.

## Security boundaries

- PKCE protects authorization-code redemption; signed state protects the authorization redirect from CSRF/state substitution.
- Provider endpoints and client credentials are configuration, not hardcoded source values.
- The OAuth access token is opaque in this implementation; userinfo is used for validation. The app does not validate JWT signatures locally, implement refresh-token rotation, revoke tokens at the provider, or provide role/scope-based authorization.
- No provider has been configured or contacted by CI. Tests use mocked provider responses.
- This is a minimal OAuth client demonstration, not a production identity deployment. Before production use, add provider-specific issuer/audience and scope enforcement, refresh/revocation strategy, CSRF review, key rotation, audit trails, rate limiting, tenant isolation and operational monitoring.
