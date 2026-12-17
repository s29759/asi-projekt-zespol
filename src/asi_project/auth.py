from __future__ import annotations

import secrets

from asi_project.settings import get_settings

API_KEY_HEADER = "X-API-Key"


def verify_api_key(provided_key: str | None) -> bool:
    """Sprawdza, czy podany klucz w nagłówku X-API-Key zgadza się z API_KEY z settings.py."""
    expected_key = get_settings().api_key
    if not expected_key or not provided_key:
        return False
    return secrets.compare_digest(provided_key, expected_key)
