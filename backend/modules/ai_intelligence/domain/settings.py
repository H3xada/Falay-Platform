"""Workspace AI settings (ADR-021). Pure data and rules; no I/O."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

SettingsMode = Literal["off", "server", "custom"]
Protocol = Literal["openai_compatible", "anthropic"]
Preset = Literal[
    "openai",
    "anthropic",
    "gemini",
    "mistral",
    "groq",
    "deepseek",
    "openrouter",
    "ollama",
    "lmstudio",
    "other",
]


@dataclass(frozen=True)
class WorkspaceAISettings:
    organization_id: uuid.UUID
    mode: SettingsMode
    protocol: Protocol | None
    preset: Preset | None
    base_url: str | None
    model: str | None
    api_key_ciphertext: str | None
    updated_at: datetime | None
    updated_by: uuid.UUID | None


def default_settings(organization_id: uuid.UUID) -> WorkspaceAISettings:
    """No saved row: the workspace follows the server's default configuration."""
    return WorkspaceAISettings(organization_id, "server", None, None, None, None, None, None, None)
