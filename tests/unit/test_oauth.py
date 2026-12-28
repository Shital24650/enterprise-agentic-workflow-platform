"""OAuth Authorization Code + PKCE tests using a mocked provider exchange."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app.api import oauth
from app.api.oauth import ACCESS_COOKIE, STATE_COOKIE, _read_state_cookie, _state_cookie
from app.config import get_settings
from app.main import app

client = TestClient(app)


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
            "oauth_scope": "openid profile",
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
    assert "httponly" in response.headers["set-cookie"].lower()


def test_callback_rejects_state_mismatch_before_token_exchange(monkeypatch) -> None:
    monkeypatch.setattr(oauth, "get_settings", configured_settings)
    response = client.get("/oauth/authorize", follow_redirects=False)
    cookie = response.cookies.get(STATE_COOKIE)
    response = client.get(
        "/oauth/callback?code=fake-code&state=attacker-state",
        cookies={STATE_COOKIE: cookie},
    )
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
    response = client.get(
        f"/oauth/callback?code=one-time-code&state={payload['state']}",
        cookies={STATE_COOKIE: state_cookie},
    )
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
    with pytest.raises(Exception):
        _read_state_cookie(configured_settings(), "tampered-cookie")
