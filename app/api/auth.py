"""Educational bearer-token authentication dependency."""
from __future__ import annotations

import hmac
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import get_settings

bearer_scheme = HTTPBearer(auto_error=False)


def require_demo_bearer(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> dict[str, str]:
    """Validate the configured demo bearer token using constant-time comparison."""
    settings = get_settings()
    expected = settings.demo_bearer_token.get_secret_value()
    supplied = credentials.credentials if credentials else ""
    if settings.auth_mode != "demo" or not expected or not hmac.compare_digest(supplied, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return {"subject": "demo-user", "auth_mode": "demo"}
