"""Encrypt workspace API keys at rest with Fernet (authenticated encryption, ADR-021)."""

from __future__ import annotations

import base64
import hashlib
import os
import pathlib
import secrets

from cryptography.fernet import Fernet, InvalidToken


class SecretBoxUnavailableError(Exception):
    """No encryption key is configured, so keys cannot be stored."""


class SecretBox:
    def __init__(self, secret: str) -> None:
        digest = hashlib.sha256(("falay-ai-keys:" + secret).encode()).digest()
        self._fernet = Fernet(base64.urlsafe_b64encode(digest))

    def encrypt(self, plaintext: str) -> str:
        return self._fernet.encrypt(plaintext.encode()).decode()

    def decrypt(self, ciphertext: str) -> str | None:
        """The plaintext, or None when it was encrypted with a different server secret."""
        try:
            return self._fernet.decrypt(ciphertext.encode()).decode()
        except (InvalidToken, ValueError):
            return None


def load_secret_box(
    secret_key: str | None, *, production: bool, data_dir: pathlib.Path
) -> SecretBox | None:
    """Server secret from settings; outside production a local one is created once."""
    if secret_key:
        return SecretBox(secret_key)
    if production:
        return None
    path = data_dir / "secret_key"
    try:
        if not path.exists():
            data_dir.mkdir(parents=True, exist_ok=True)
            path.write_text(secrets.token_urlsafe(48), encoding="utf-8")
            os.chmod(path, 0o600)
        return SecretBox(path.read_text(encoding="utf-8").strip())
    except OSError:
        return None
