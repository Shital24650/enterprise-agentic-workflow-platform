"""OAuth Authorization Code + PKCE tests using a mocked provider exchange."""
import asyncio
import base64
import hashlib
import logging
from urllib.parse import parse_qs, urlparse

import httpx
import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api import oauth
from app.api.oauth import (
    ACCESS_COOKIE,
    STATE_COOKIE,
    _exchange_code,
    _read_state_cookie,
    fetch_oauth_principal,
)
from app.config import get_settings
from app.main import app

client = TestClient(app)


@pytest.fixture(autouse=True)
def clear_test_client_cookies():
    """Prevent one test's OAuth cookie from authenticating a later test."""
    client.cookies.clear()


def configured_settings():
    settings = get_settings().model_copy(
        update={
            "auth_mode": "oauth",
            "oauth_client_id": "demo-client",
            "oauth_client_secret": None,
            "oauth_authorization_url": "https://identity.example/authorize",
            "oauth_token_url": "https://identity.example/token",
            "oauth_userinfo_url": "https://identity.example/userinfo",
            "oauth_redirect_uri": "http://testserver/oauth/callback",
            "oauth_scope": "profile",
            "oauth_state_secret": SecretStr("test-state-secret-not-for-production"),
            "oauth_cookie_secure": False,
            "oauth_timeout_seconds": 2.0,
        }
    )
    return settings


def test_authorize_redirect_uses_pkce_s256_and_state_cookie(monkeypatch) -> None:
    monkeypatch.setattr(oauth, "get_settings", configured_settings)
    response = client.get("/oauth/authorize", follow_redirects=False)
    assert response.status_code == 302
    assert "code_challenge_method=S256" in response.headers["location"]
    assert "code_challenge=" in response.headers["location"]
    assert "state=" in response.headers["location"]
    cookie = response.cookies.get(STATE_COOKIE)
    assert cookie
    payload = _read_state_cookie(configured_settings(), cookie)
    assert len(payload["verifier"]) >= 43
    params = parse_qs(urlparse(response.headers["location"]).query)
    assert params["code_challenge_method"] == ["S256"]
    assert params["redirect_uri"] == ["http://testserver/oauth/callback"]
    expected = base64.urlsafe_b64encode(
        hashlib.sha256(payload["verifier"].encode("ascii")).digest()
    ).rstrip(b"=").decode("ascii")
    assert params["code_challenge"] == [expected]
    assert "httponly" in response.headers["set-cookie"].lower()


def test_callback_rejects_state_mismatch_before_token_exchange(monkeypatch) -> None:
    monkeypatch.setattr(oauth, "get_settings", configured_settings)
    client.get("/oauth/authorize", follow_redirects=False)
    response = client.get("/oauth/callback?code=fake-code&state=attacker-state")
    assert response.status_code == 400
    assert response.json()["detail"] == "OAuth state mismatch"


def test_callback_sets_httponly_cookie_and_never_returns_access_token(monkeypatch) -> None:
    monkeypatch.setattr(oauth, "get_settings", configured_settings)

    async def fake_exchange(code, verifier, settings):
        assert code == "one-time-code"
        assert verifier
        return {"access_token": "opaque-access-token", "expires_in": 3600, "subject": "user-42"}

    monkeypatch.setattr(oauth, "_exchange_code", fake_exchange)
    start = client.get("/oauth/authorize", follow_redirects=False)
    state_cookie = start.cookies.get(STATE_COOKIE)
    payload = _read_state_cookie(configured_settings(), state_cookie)
    response = client.get(f"/oauth/callback?code=one-time-code&state={payload['state']}")
    assert response.status_code == 200
    assert response.json() == {
        "authenticated": True,
        "subject": "user-42",
        "token_type": "Bearer",
    }
    assert "opaque-access-token" not in response.text
    assert ACCESS_COOKIE in response.headers["set-cookie"]
    assert "httponly" in response.headers["set-cookie"].lower()


def test_oauth_session_rejects_missing_cookie(monkeypatch) -> None:
    monkeypatch.setattr(oauth, "get_settings", configured_settings)
    response = client.get("/oauth/session")
    assert response.status_code == 401


def test_state_cookie_rejects_tampering() -> None:
    with pytest.raises(HTTPException):
        _read_state_cookie(configured_settings(), "tampered-cookie")


def test_oauth_protected_workflow_requires_verified_session(monkeypatch) -> None:
    from app.api import auth

    monkeypatch.setattr(auth, "get_settings", configured_settings)

    async def fake_principal(token, settings):
        assert token == "valid-token"
        return {"subject": "user-42", "auth_mode": "oauth"}

    monkeypatch.setattr(auth, "fetch_oauth_principal", fake_principal)
    unauthorized = client.post("/api/v1/workflow", json={"query": "remote work policy"})
    assert unauthorized.status_code == 401

    client.cookies.set(ACCESS_COOKIE, "valid-token")
    authorized = client.post(
        "/api/v1/workflow",
        json={"query": "remote work policy"},
    )
    assert authorized.status_code == 200
    assert authorized.json()["status"] == "completed"


def test_oauth_token_exchange_uses_pkce_verifier_and_userinfo(monkeypatch, caplog) -> None:
    settings = configured_settings()
    requests = []
    caplog.set_level(logging.INFO)

    def handler(request):
        requests.append(request)
        if request.url.path == "/token":
            assert request.content
            return httpx.Response(
                200,
                json={"access_token": "opaque-token", "token_type": "Bearer", "expires_in": 30},
            )
        assert request.headers["Authorization"] == "Bearer opaque-token"
        return httpx.Response(200, json={"sub": "user-42"})

    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        oauth.httpx,
        "AsyncClient",
        lambda timeout: real_client(transport=transport, timeout=timeout),
    )
    result = asyncio.run(_exchange_code("one-time-code", "pkce-verifier", settings))
    assert result["subject"] == "user-42"
    assert result["access_token"] == "opaque-token"
    assert result["expires_in"] == 30
    assert len(requests) == 2
    assert b"code_verifier=pkce-verifier" in requests[0].content
    assert "opaque-token" not in caplog.text
    assert "pkce-verifier" not in caplog.text


def test_oauth_token_exchange_rejects_invalid_access_token(monkeypatch) -> None:
    settings = configured_settings()

    def handler(request):
        return httpx.Response(401, json={"error": "invalid_token"})

    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        oauth.httpx,
        "AsyncClient",
        lambda timeout: real_client(transport=transport, timeout=timeout),
    )
    with pytest.raises(HTTPException) as exc:
        asyncio.run(fetch_oauth_principal("expired-token", settings))
    assert getattr(exc.value, "status_code", None) == 401



def test_oauth_authorize_fails_closed_when_provider_is_not_configured(monkeypatch) -> None:
    monkeypatch.setattr(oauth, "get_settings", get_settings)
    response = client.get("/oauth/authorize")
    assert response.status_code == 503


def test_oauth_authorization_cookie_is_secure_when_configured(monkeypatch) -> None:
    monkeypatch.setattr(
        oauth,
        "get_settings",
        lambda: configured_settings().model_copy(update={"oauth_cookie_secure": True}),
    )
    response = client.get("/oauth/authorize", follow_redirects=False)
    assert response.status_code == 302
    assert "secure" in response.headers["set-cookie"].lower()


def test_oauth_protected_workflow_rejects_expired_token(monkeypatch) -> None:
    from app.api import auth

    monkeypatch.setattr(auth, "get_settings", configured_settings)

    async def reject_expired_token(token, settings):
        raise HTTPException(status_code=401, detail="OAuth access token is invalid or expired")

    monkeypatch.setattr(auth, "fetch_oauth_principal", reject_expired_token)
    client.cookies.set(ACCESS_COOKIE, "expired-token")
    response = client.post(
        "/api/v1/workflow",
        json={"query": "remote work policy"},
    )
    assert response.status_code == 401



def test_oauth_token_exchange_rejects_nonpositive_expiry(monkeypatch) -> None:
    settings = configured_settings()

    def handler(request):
        return httpx.Response(
            200,
            json={"access_token": "opaque-token", "token_type": "Bearer", "expires_in": 0},
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.AsyncClient
    monkeypatch.setattr(
        oauth.httpx,
        "AsyncClient",
        lambda timeout: real_client(transport=transport, timeout=timeout),
    )
    with pytest.raises(HTTPException, match="invalid token expiry"):
        asyncio.run(_exchange_code("one-time-code", "pkce-verifier", settings))
