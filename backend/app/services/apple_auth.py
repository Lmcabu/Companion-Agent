"""Verify Apple Sign-In identity tokens (RS256 JWTs signed by Apple)."""

import logging

import httpx
import jwt
from jwt.algorithms import RSAAlgorithm

log = logging.getLogger(__name__)

APPLE_KEYS_URL = "https://appleid.apple.com/auth/keys"
APPLE_ISSUER = "https://appleid.apple.com"

# Simple in-process cache — keys rotate rarely (Apple publishes ~3 at a time)
_cached_keys: list[dict] | None = None


def _fetch_apple_keys() -> list[dict]:
    global _cached_keys
    if _cached_keys:
        return _cached_keys
    resp = httpx.get(APPLE_KEYS_URL, timeout=10)
    resp.raise_for_status()
    _cached_keys = resp.json()["keys"]
    return _cached_keys


def verify_apple_identity_token(identity_token: str, bundle_id: str) -> str:
    """Verify an Apple identity token.

    Returns the stable Apple ``sub`` claim (e.g. ``000000.abc123...``).
    Raises ``ValueError`` on any failure.
    """
    try:
        header = jwt.get_unverified_header(identity_token)
    except jwt.DecodeError as exc:
        raise ValueError(f"malformed identity token: {exc}") from exc

    kid = header.get("kid")
    keys = _fetch_apple_keys()
    matching = next((k for k in keys if k["kid"] == kid), None)

    if matching is None:
        # Key may have rotated — bust cache and retry once
        global _cached_keys
        _cached_keys = None
        keys = _fetch_apple_keys()
        matching = next((k for k in keys if k["kid"] == kid), None)

    if matching is None:
        raise ValueError(f"no Apple public key found for kid={kid!r}")

    public_key = RSAAlgorithm.from_jwk(matching)

    try:
        payload = jwt.decode(
            identity_token,
            public_key,
            algorithms=["RS256"],
            audience=bundle_id,
            issuer=APPLE_ISSUER,
        )
    except jwt.ExpiredSignatureError as exc:
        raise ValueError("Apple identity token has expired") from exc
    except jwt.InvalidAudienceError as exc:
        raise ValueError(f"wrong audience — expected {bundle_id!r}") from exc
    except jwt.PyJWTError as exc:
        raise ValueError(f"token verification failed: {exc}") from exc

    sub = payload.get("sub")
    if not sub:
        raise ValueError("missing sub claim in Apple token")
    return sub
