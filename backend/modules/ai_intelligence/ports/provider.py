"""Provider-neutral port. Adapters own every wire-protocol detail."""

from __future__ import annotations

from typing import Protocol


class ProviderUnavailableError(Exception):
    """The provider could not be reached or refused the request."""


class ProviderTimeoutError(ProviderUnavailableError):
    """The provider did not answer within the configured time."""


class TextModel(Protocol):
    @property
    def provider(self) -> str: ...

    @property
    def model(self) -> str: ...

    def complete(self, system: str, user: str) -> str:
        """Return the raw text answer; raise ProviderUnavailableError or ProviderTimeoutError."""
        ...
