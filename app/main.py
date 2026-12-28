"""FastAPI application entry point."""
from fastapi import FastAPI

from app.api.routes import router
from app.config import get_settings

settings = get_settings()
app = FastAPI(title=settings.app_name, version="0.2.0")
app.include_router(router)


@app.get("/health", tags=["system"])
def health() -> dict[str, str]:
    """Return process health without exposing configuration or secrets."""
    return {"status": "ok", "service": settings.app_name}
