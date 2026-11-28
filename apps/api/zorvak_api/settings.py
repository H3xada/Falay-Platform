"""Runtime configuration loaded from environment variables (prefix ``ZORVAK_``).

Secure defaults: AI disabled, interactive docs off in production, and production refuses
to start with wildcard/insecure CORS origins or without a database URL.
"""

from functools import lru_cache
from typing import Literal, Self

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="ZORVAK_", env_file=".env", extra="ignore")

    env: Literal["development", "test", "production"] = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = Field(default="http://localhost:3000")
    ai_provider: Literal["disabled", "local", "byo-key"] = "disabled"
    database_url: str | None = None
    enable_api_docs: bool | None = None
    session_ttl_hours: int = Field(default=12, ge=1, le=24 * 30)
    allow_registration: bool = True

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def api_docs_enabled(self) -> bool:
        if self.enable_api_docs is not None:
            return self.enable_api_docs
        return self.env != "production"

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
