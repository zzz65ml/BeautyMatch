from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit


def validate_public_https_url(value: str, field_name: str) -> str:
    parsed = urlsplit(value)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError(f"{field_name} must be an absolute HTTPS URL.")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError(f"{field_name} must not contain embedded credentials.")
    if parsed.port not in (None, 443):
        raise ValueError(f"{field_name} must use the standard HTTPS port.")

    hostname = parsed.hostname.rstrip(".").lower()
    if hostname in {"localhost", "example", "invalid", "test"} or hostname.endswith(
        (".localhost", ".local", ".internal", ".example", ".invalid", ".test")
    ):
        raise ValueError(f"{field_name} must use a public hostname.")
    try:
        ipaddress.ip_address(hostname)
    except ValueError:
        pass
    else:
        raise ValueError(f"{field_name} must use a public DNS hostname, not an IP.")
    if "." not in hostname:
        raise ValueError(f"{field_name} must use a fully qualified hostname.")
    return value
