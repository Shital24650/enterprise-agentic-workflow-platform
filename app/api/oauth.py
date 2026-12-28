"""Minimal OAuth 2.0 Authorization Code client with PKCE (S256).

Configure an existing standards-compliant identity provider. This module is an OAuth
client, not an authorization server. Access tokens are held in an HttpOnly cookie
and checked against the configured userinfo endpoint before protected API access.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from functools import wraps
from typing import Any
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, HTTPException, Request, Response, status
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from starlette.responses import RedirectResponse

from app.config import Settings, get_settings
from app.observability import trace_span

router = APIRouter(prefix="/oauth", tags=["oauth"])


def _traced(operation: str):
    """Trace an async OAuth operation without recording credentials or payloads."""
    def decorate(function):
        @wraps(function)
        async def wrapped(*args, **kwargs):
            with trace_span("oauth", operation):
                return await function(*args, **kwargs)
        return wrapped
    return decorate


STATE_COOKIE = "oauth_pkce_state"
ACCESS_COOKIE = "oauth_access_token"
STATE_MAX_AGE_SECONDS = 600


def _required_settings(settings: Settings) -> tuple[str, str, str, str, str]:
    values = (
        settings.oauth_client_id,
        settings.oauth_authorization_url,
        settings.oauth_token_url,
        settings.oauth_userinfo_url,
        settings.oauth_redirect_uri,
    )
    if not all(values):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OAuth provider is not configured",
        )
    if settings.oauth_state_secret is None or not settings.oauth_state_secret.get_secret_value():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="OAuth state-signing secret is not configured",
        )
    return values  # type: ignore[return-value]


def _serializer(settings: Settings) -> URLSafeTimedSerializer:
    if settings.oauth_state_secret is None:
        raise HTTPException(status_code=503, detail="OAuth state-signing secret is not configured")
    return URLSafeTimedSerializer(
        settings.oauth_state_secret.get_secret_value(),
        salt="enterprise-agentic-workflow-oauth-state",
    )


def _pkce_pair() -> tuple[str, str]:
    verifier = secrets.token_urlsafe(64)
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    challenge = base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")
    return verifier, challenge


def _state_cookie(settings: Settings, state: str, verifier: str) -> str:
    return _serializer(settings).dumps({"state": state, "verifier": verifier})


def _read_state_cookie(settings: Settings, cookie: str) -> dict[str, str]:
    try:
        payload = _serializer(settings).loads(cookie, max_age=STATE_MAX_AGE_SECONDS)
    except (BadSignature, SignatureExpired) as exc:
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state") from exc
    if not isinstance(payload, dict) or not isinstance(payload.get("state"), str) or not isinstance(
        payload.get("verifier"), str
    ):
        raise HTTPException(status_code=400, detail="Invalid OAuth state payload")
    return payload


@router.get("/authorize")
@_traced("authorize")
async def authorize() -> RedirectResponse:
    """Begin Authorization Code flow with PKCE S256."""
    settings = get_settings()
    client_id, authorization_url, _, _, redirect_uri = _required_settings(settings)
    state = secrets.token_urlsafe(32)
    verifier, challenge = _pkce_pair()
    params = {
        "response_type": "code",
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": settings.oauth_scope,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    response = RedirectResponse(f"{authorization_url}?{urlencode(params)}", status_code=302)
    response.set_cookie(
        STATE_COOKIE,
        _state_cookie(settings, state, verifier),
        max_age=STATE_MAX_AGE_SECONDS,
        httponly=True,
        secure=settings.oauth_cookie_secure,
        samesite="lax",
        path="/oauth",
    )
    return response


@_traced("token.exchange")
async def _exchange_code(code: str, verifier: str, settings: Settings) -> dict[str, Any]:
    """Exchange an authorization code; provider credentials never enter logs or output."""
    client_id, _, token_url, userinfo_url, redirect_uri = _required_settings(settings)
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": redirect_uri,
        "code_verifier": verifier,
    }
    auth = None
    if settings.oauth_client_secret is not None:
        secret = settings.oauth_client_secret.get_secret_value()
        if secret:
            auth = (client_id, secret)
        else:
            data["client_id"] = client_id
    else:
        data["client_id"] = client_id
    try:
        async with httpx.AsyncClient(timeout=settings.oauth_timeout_seconds) as client:
            token_response = await client.post(token_url, data=data, auth=auth)
            token_response.raise_for_status()
            token_payload = token_response.json()
            if not isinstance(token_payload, dict):
                raise HTTPException(status_code=502, detail="OAuth token response is invalid")
            access_token = token_payload.get("access_token")
            token_type = str(token_payload.get("token_type", "")).lower()
            if (
                not isinstance(access_token, str)
                or not access_token
                or token_type != "bearer"
            ):
                raise HTTPException(
                    status_code=502,
                    detail="OAuth provider returned an invalid token",
                )
            raw_expiry = token_payload.get("expires_in", 3600)
            try:
                expires_in = int(raw_expiry)
            except (TypeError, ValueError) as exc:
                raise HTTPException(
                    status_code=502,
                    detail="OAuth provider returned an invalid token expiry",
                ) from exc
            if isinstance(raw_expiry, bool) or expires_in <= 0:
                raise HTTPException(
                    status_code=502,
                    detail="OAuth provider returned an invalid token expiry",
                )
            user_response = await client.get(
                userinfo_url,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            user_response.raise_for_status()
            user = user_response.json()
            if not isinstance(user, dict) or not user.get("sub"):
                raise HTTPException(status_code=502, detail="OAuth userinfo response is invalid")
            return {
                "access_token": access_token,
                "expires_in": min(expires_in, 86400),
                "subject": str(user["sub"]),
            }
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="OAuth provider timed out") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502, detail="OAuth provider request failed"
        ) from exc
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=502, detail="OAuth provider response was malformed"
        ) from exc


@router.get("/callback")
@_traced("callback")
async def callback(
    request: Request,
    response: Response,
    code: str,
    state: str,
) -> dict[str, object]:
    """Validate state, exchange code using the PKCE verifier and set a secure session cookie."""
    settings = get_settings()
    _, _, _, _, _ = _required_settings(settings)
    if not code or len(code) > 4096 or not state or len(state) > 512:
        raise HTTPException(status_code=400, detail="Invalid OAuth callback parameters")
    cookie = request.cookies.get(STATE_COOKIE)
    if not cookie:
        raise HTTPException(status_code=400, detail="Missing OAuth state cookie")
    payload = _read_state_cookie(settings, cookie)
    if not hmac.compare_digest(payload["state"], state):
        raise HTTPException(status_code=400, detail="OAuth state mismatch")
    token = await _exchange_code(code, payload["verifier"], settings)
    response.set_cookie(
        ACCESS_COOKIE,
        token["access_token"],
        max_age=token["expires_in"],
        httponly=True,
        secure=settings.oauth_cookie_secure,
        samesite="lax",
        path="/",
    )
    response.delete_cookie(STATE_COOKIE, path="/oauth")
    return {"authenticated": True, "subject": token["subject"], "token_type": "Bearer"}


@_traced("userinfo.verify")
async def fetch_oauth_principal(access_token: str, settings: Settings) -> dict[str, str]:
    """Validate an opaque access token by asking the configured provider userinfo endpoint."""
    _, _, _, userinfo_url, _ = _required_settings(settings)
    try:
        async with httpx.AsyncClient(timeout=settings.oauth_timeout_seconds) as client:
            result = await client.get(
                userinfo_url,
                headers={"Authorization": f"Bearer {access_token}"},
            )
            if result.status_code == 401:
                raise HTTPException(
                    status_code=401,
                    detail="OAuth access token is invalid or expired",
                )
            result.raise_for_status()
            claims = result.json()
            subject = claims.get("sub") if isinstance(claims, dict) else None
            if not subject:
                raise HTTPException(status_code=401, detail="OAuth identity is invalid")
            return {"subject": str(subject), "auth_mode": "oauth"}
    except httpx.TimeoutException as exc:
        raise HTTPException(status_code=504, detail="OAuth provider timed out") from exc
    except httpx.HTTPError as exc:
        raise HTTPException(
            status_code=502, detail="OAuth identity verification failed"
        ) from exc
    except (TypeError, ValueError) as exc:
        raise HTTPException(
            status_code=502, detail="OAuth userinfo response was malformed"
        ) from exc


@router.get("/session")
@_traced("session")
async def session(request: Request) -> dict[str, str]:
    """Return the verified principal; never return the access token."""
    settings = get_settings()
    token = request.cookies.get(ACCESS_COOKIE)
    if not token:
        raise HTTPException(status_code=401, detail="Not authenticated")
    return await fetch_oauth_principal(token, settings)


@router.post("/logout")
@_traced("logout")
async def logout(response: Response) -> dict[str, bool]:
    """Clear the local OAuth access-token cookie."""
    response.delete_cookie(ACCESS_COOKIE, path="/")
    return {"logged_out": True}
