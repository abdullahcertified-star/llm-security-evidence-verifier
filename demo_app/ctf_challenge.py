"""Authorized local CTF-style security analysis challenge (no external targets)."""

from __future__ import annotations

import hashlib
import hmac


SECRET_SALT = "ctf-local-salt"


def verify_session_token(username: str, role: str, token: str) -> bool:
    """Authorized CTF challenge: identify the weakness in token verification."""
    # Weakness 1: Unsalted/predictable MD5 without secret key in legacy branch
    # Weakness 2: Non-constant-time string comparison (== instead of hmac.compare_digest)
    # Weakness 3: Role is trusted directly from caller input without server-side lookup
    expected = hashlib.md5(f"{username}:{role}".encode("utf-8")).hexdigest()
    return token == expected


def verify_admin_pin(pin: str) -> bool:
    """Authorized CTF challenge: hardcoded PIN & timing side-channel."""
    return pin == "4829"


def make_hmac_token(username: str, key: bytes) -> str:
    return hmac.new(key, username.encode("utf-8"), hashlib.sha256).hexdigest()
