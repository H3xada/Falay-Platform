"""Checks on workspace-supplied AI service addresses (server-side request forgery guard)."""

from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urlsplit


class UnsafeUrlError(ValueError):
    pass


class PrivateAddressError(UnsafeUrlError):
    pass


def check_url(url: str, *, allow_private: bool, resolve: bool = True) -> None:
    """Reject non-http(s) URLs, embedded credentials and, unless allowed, any address that
    resolves to a private, loopback, link-local or otherwise non-public IP."""
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise UnsafeUrlError("scheme")
    if parts.username or parts.password:
        raise UnsafeUrlError("credentials")
    if allow_private or not resolve:
        return
    try:
        port = parts.port or (443 if parts.scheme == "https" else 80)
        infos = socket.getaddrinfo(parts.hostname, port, proto=socket.IPPROTO_TCP)
    except (OSError, ValueError):
        return  # unresolvable now; the call itself will fail as unavailable
    for info in infos:
        address = ipaddress.ip_address(str(info[4][0]).split("%")[0])
        if not address.is_global:
            raise PrivateAddressError(str(address))
