"""Per-process AI wiring: the server default model, key encryption and workspace resolution."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from backend.modules.ai_intelligence.domain.analysis import FallbackReason
from backend.modules.ai_intelligence.domain.settings import WorkspaceAISettings
from backend.modules.ai_intelligence.infrastructure.providers import AIConfig, build_model
from backend.modules.ai_intelligence.infrastructure.secrets import SecretBox
from backend.modules.ai_intelligence.ports.provider import TextModel
from backend.shared.infrastructure.rate_limit import SlidingWindowLimiter

ANALYSES_PER_MINUTE = 20


@dataclass
class AIRuntime:
    server_model: TextModel | None = None
    secret_box: SecretBox | None = None
    allow_private_network: bool = True
    timeout_seconds: float = 30.0
    model_factory: Callable[[AIConfig], TextModel | None] = build_model
    limiter: SlidingWindowLimiter = field(
        default_factory=lambda: SlidingWindowLimiter(ANALYSES_PER_MINUTE, 60)
    )

    def model_for(
        self, settings: WorkspaceAISettings, api_key: str | None = None
    ) -> tuple[TextModel | None, FallbackReason]:
        """The model this workspace uses, or None with the reason there is none.

        ``api_key`` overrides the stored key (used to test an unsaved draft)."""
        if settings.mode == "off":
            return None, "disabled"
        if settings.mode == "server":
            return self.server_model, "unconfigured"
        if api_key is None and settings.api_key_ciphertext:
            if self.secret_box is None:
                return None, "unavailable"
            api_key = self.secret_box.decrypt(settings.api_key_ciphertext)
            if api_key is None:  # encrypted with a different server secret
                return None, "unavailable"
        model = self.model_factory(
            AIConfig(
                provider=settings.protocol or "disabled",
                base_url=settings.base_url,
                api_key=api_key,
                model=settings.model,
                timeout_seconds=self.timeout_seconds,
                allow_private_network=self.allow_private_network,
            )
        )
        return model, "unconfigured"
