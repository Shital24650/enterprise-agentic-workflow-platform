"""Centralized, environment-driven application settings."""
from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime configuration; secrets are never embedded in source."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Enterprise Agentic Workflow Platform"
    app_env: str = "development"
    log_level: str = "INFO"
    auth_mode: str = "demo"
    demo_bearer_token: SecretStr = Field(default=SecretStr(""))
    oauth_client_id: str | None = None
    oauth_client_secret: SecretStr | None = None
    oauth_authorization_url: str | None = None
    oauth_token_url: str | None = None
    oauth_userinfo_url: str | None = None
    oauth_redirect_uri: str | None = None
    oauth_scope: str = "openid profile"
    oauth_state_secret: SecretStr | None = None
    oauth_cookie_secure: bool = True
    oauth_timeout_seconds: float = Field(default=10.0, gt=0, le=60)
    llm_provider: str = "mock"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-2.0-flash"
    chroma_persist_dir: str = "./chroma_db"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    max_agent_steps: int = Field(default=8, ge=1, le=20)
    mcp_enabled: bool = True
    mcp_timeout_seconds: float = Field(default=15.0, gt=0, le=60)
    otel_enabled: bool = False
    otel_otlp_endpoint: str | None = None
    otel_service_name: str = "enterprise-agentic-workflow"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
