"""Runtime configuration loaded from environment variables (prefix ``ZORVAK_``).

Secure defaults: AI disabled, interactive docs off in production, and production refuses
to start with wildcard/insecure CORS origins or without a database URL.
"""

from functools import lru_cache
from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ZORVAK_", env_file=".env", extra="ignore")

    env: Literal["development", "test", "production"] = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = Field(default="http://localhost:3000")
    # Any model API (ADR-020): "openai_compatible" covers OpenAI, Gemini, Mistral, Groq,
    # DeepSeek, OpenRouter, Ollama, LM Studio, vLLM...; "anthropic" uses the Messages API.
    ai_provider: Literal["disabled", "openai_compatible", "anthropic"] = "disabled"
    ai_base_url: str | None = None
    ai_api_key: SecretStr | None = None
    ai_model: str | None = None
    ai_timeout_seconds: float = Field(default=30.0, ge=1, le=300)
    # Workspace admins may set AI services on private/local addresses (e.g. Ollama on this
    # server). Default: allowed outside production, refused in production (ADR-021).
    ai_allow_private_network: bool | None = None
    # Encrypts workspace AI API keys at rest. Required in production to store keys.
    secret_key: SecretStr | None = None
    database_url: str | None = None
    enable_api_docs: bool | None = None
    session_ttl_hours: int = Field(default=12, ge=1, le=24 * 30)
    allow_registration: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def ai_private_network_allowed(self) -> bool:
        if self.ai_allow_private_network is not None:
            return self.ai_allow_private_network
        return self.env != "production"

    @property
    def api_docs_enabled(self) -> bool:
        if self.enable_api_docs is not None:
            return self.enable_api_docs
        return self.env != "production"

    @model_validator(mode="after")
    def _ai_config(self) -> Self:
        if self.ai_provider == "disabled":
            return self
        problems: list[str] = []
        if not self.ai_model:
            problems.append("ZORVAK_AI_MODEL is required when ZORVAK_AI_PROVIDER is set")
        if self.ai_provider == "openai_compatible" and not self.ai_base_url:
            problems.append("ZORVAK_AI_BASE_URL is required for openai_compatible")
        if self.ai_base_url and not self.ai_base_url.startswith(("http://", "https://")):
            problems.append("ZORVAK_AI_BASE_URL must start with http:// or https://")
        if problems:
            raise ValueError("; ".join(problems))
        return self

    @model_validator(mode="after")
    def _production_guards(self) -> Self:
        if self.env != "production":
            return self
        problems: list[str] = []
        for origin in self.cors_origin_list:
            if origin == "*" or not origin.startswith("https://"):
                problems.append(f"CORS origin must be explicit https in production: {origin!r}")
        if not self.database_url:
            problems.append("ZORVAK_DATABASE_URL is required in production")
        if problems:
            raise ValueError("; ".join(problems))
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
