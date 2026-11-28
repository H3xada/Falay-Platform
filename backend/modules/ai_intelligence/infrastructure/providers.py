"""HTTP adapters for any model API, using only the standard library.

Two wire protocols cover practically every provider:
- ``openai_compatible``: POST {base_url}/chat/completions (OpenAI, Gemini's OpenAI endpoint,
  Mistral, Groq, DeepSeek, OpenRouter, Together, Ollama, LM Studio, vLLM, llama.cpp, ...).
- ``anthropic``: POST {base_url}/v1/messages.

Secrets and task text are never logged; failures are logged with a reason and status only.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Literal

from backend.modules.ai_intelligence.infrastructure.url_guard import UnsafeUrlError, check_url
from backend.modules.ai_intelligence.ports.provider import (
    ProviderTimeoutError,
    ProviderUnavailableError,
    TextModel,
)

log = logging.getLogger(__name__)

ProviderKind = Literal["disabled", "openai_compatible", "anthropic"]
MAX_RESPONSE_BYTES = 1_000_000
ANTHROPIC_DEFAULT_URL = "https://api.anthropic.com"


@dataclass(frozen=True)
class AIConfig:
    provider: ProviderKind = "disabled"
    base_url: str | None = None
    api_key: str | None = None
    model: str | None = None
    timeout_seconds: float = 30.0
    max_output_tokens: int = 1200
    # False for workspace-supplied addresses on deployments that forbid private networks.
    allow_private_network: bool = True


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """Never follow redirects: a redirect could point a request at an internal address."""

    def redirect_request(self, *args: Any, **kwargs: Any) -> None:
        return None


_OPENER = urllib.request.build_opener(_NoRedirect)


def _post_json(
    url: str,
    headers: dict[str, str],
    body: dict[str, Any],
    timeout: float,
    allow_private: bool = True,
) -> Any:
    try:
        check_url(url, allow_private=allow_private)
    except UnsafeUrlError as exc:
        log.warning("AI provider address rejected: %s", type(exc).__name__)
        raise ProviderUnavailableError("address not allowed") from exc
    request = urllib.request.Request(  # noqa: S310 - scheme checked above
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Accept": "application/json", **headers},
        method="POST",
    )
    try:
        with _OPENER.open(request, timeout=timeout) as response:
            payload = response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.HTTPError as exc:
        log.warning("AI provider returned HTTP %s", exc.code)
        raise ProviderUnavailableError(f"HTTP {exc.code}") from exc
    except TimeoutError as exc:
        log.warning("AI provider timed out after %ss", timeout)
        raise ProviderTimeoutError("timed out") from exc
    except urllib.error.URLError as exc:
        if isinstance(exc.reason, TimeoutError):
            raise ProviderTimeoutError("timed out") from exc
        log.warning("AI provider unreachable: %s", type(exc.reason).__name__)
        raise ProviderUnavailableError("unreachable") from exc
    except OSError as exc:
        log.warning("AI provider connection failed: %s", type(exc).__name__)
        raise ProviderUnavailableError("connection failed") from exc
    if len(payload) > MAX_RESPONSE_BYTES:
        raise ProviderUnavailableError("response too large")
    try:
        return json.loads(payload)
    except ValueError as exc:
        raise ProviderUnavailableError("response is not JSON") from exc


class OpenAICompatibleModel:
    def __init__(self, config: AIConfig) -> None:
        self._config = config
        self._url = (config.base_url or "").rstrip("/") + "/chat/completions"
        self._json_mode = True

    @property
    def provider(self) -> str:
        return "openai_compatible"

    @property
    def model(self) -> str:
        return self._config.model or ""

    def complete(self, system: str, user: str) -> str:
        headers = (
            {"Authorization": f"Bearer {self._config.api_key}"} if self._config.api_key else {}
        )
        body: dict[str, Any] = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "temperature": 0.2,
            "max_tokens": self._config.max_output_tokens,
        }
        if self._json_mode:
            body["response_format"] = {"type": "json_object"}
        try:
            data = _post_json(
                self._url,
                headers,
                body,
                self._config.timeout_seconds,
                self._config.allow_private_network,
            )
        except ProviderUnavailableError as exc:
            # Some compatible servers reject response_format; retry once without it.
            if not self._json_mode or str(exc) not in {"HTTP 400", "HTTP 422"}:
                raise
            self._json_mode = False
            body.pop("response_format")
            data = _post_json(
                self._url,
                headers,
                body,
                self._config.timeout_seconds,
                self._config.allow_private_network,
            )
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderUnavailableError("unexpected response shape") from exc
        if not isinstance(content, str):
            raise ProviderUnavailableError("unexpected response shape")
        return content


class AnthropicModel:
    def __init__(self, config: AIConfig) -> None:
        self._config = config
        self._url = (config.base_url or ANTHROPIC_DEFAULT_URL).rstrip("/") + "/v1/messages"

    @property
    def provider(self) -> str:
        return "anthropic"

    @property
    def model(self) -> str:
        return self._config.model or ""

    def complete(self, system: str, user: str) -> str:
        headers = {"anthropic-version": "2023-06-01"}
        if self._config.api_key:
            headers["x-api-key"] = self._config.api_key
        body = {
            "model": self.model,
            "max_tokens": self._config.max_output_tokens,
            "temperature": 0.2,
            "system": system,
            "messages": [{"role": "user", "content": user}],
        }
        data = _post_json(
            self._url,
            headers,
            body,
            self._config.timeout_seconds,
            self._config.allow_private_network,
        )
        try:
            parts = [p["text"] for p in data["content"] if p.get("type") == "text"]
        except (KeyError, TypeError) as exc:
            raise ProviderUnavailableError("unexpected response shape") from exc
        if not parts:
            raise ProviderUnavailableError("unexpected response shape")
        return "".join(parts)


def build_model(config: AIConfig) -> TextModel | None:
    """The configured model adapter, or None when AI is switched off."""
    if config.provider == "disabled" or not config.model:
        return None
    if config.provider == "anthropic":
        return AnthropicModel(config)
    return OpenAICompatibleModel(config)
