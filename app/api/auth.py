"""Authentication dependency supporting demo bearer or verified OAuth sessions."""
from __future__ import annotations

import hmac
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.api.oauth import ACCESS_COOKIE, fetch_oauth_principal
from app.config import get_settings

bearer_scheme = HTTPBearer(auto_error=False)


async def require_principal(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    oauth_access_token: Annotated[str | None, Cookie(alias=ACCESS_COOKIE)] = None,
) -> dict[str, str]:
    """Authenticate via provider-verified OAuth cookie or local demo bearer token."""
    settings = get_settings()
    if settings.auth_mode == "oauth":
        if not oauth_access_token:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="OAuth session required",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return await fetch_oauth_principal(oauth_access_token, settings)
    expected = settings.demo_bearer_token.get_secret_value()
    supplied = credentials.credentials if credentials else ""
    if settings.auth_mode == "demo" and not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Demo bearer authentication is not configured",
        )
    if settings.auth_mode != "demo" or not hmac.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"subject": "demo-user", "auth_mode": "demo"}
