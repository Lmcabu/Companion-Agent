"""Sign in with Apple → issue a session JWT."""

import logging
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt as pyjwt
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.config import get_settings
from app.deps import get_supabase_service
from app.services.apple_auth import verify_apple_identity_token
from app.services.supabase_service import SupabaseService

log = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["auth"])

SESSION_TTL_DAYS = 30


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------

class AppleSignInRequest(BaseModel):
    identity_token: str
    full_name: str | None = None


class AuthResponse(BaseModel):
    user_id: str
    session_token: str
    is_new_user: bool


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _issue_session_token(user_id: str, secret: str) -> str:
    if not secret:
        raise RuntimeError("JWT_SECRET is not configured")
    payload = {
        "sub": user_id,
        "iat": datetime.now(UTC),
        "exp": datetime.now(UTC) + timedelta(days=SESSION_TTL_DAYS),
    }
    return pyjwt.encode(payload, secret, algorithm="HS256")


def verify_session_token(token: str, secret: str) -> str:
    """Verify a Bellis session JWT. Returns user_id or raises ValueError."""
    try:
        payload = pyjwt.decode(token, secret, algorithms=["HS256"])
        return payload["sub"]
    except pyjwt.PyJWTError as exc:
        raise ValueError(f"invalid session token: {exc}") from exc


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@router.post("/apple", response_model=AuthResponse)
def sign_in_with_apple(
    body: AppleSignInRequest,
    store: SupabaseService = Depends(get_supabase_service),
) -> AuthResponse:
    settings = get_settings()

    try:
        apple_sub = verify_apple_identity_token(
            body.identity_token,
            bundle_id=settings.apple_bundle_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    except Exception as exc:
        log.exception("Apple token verification error")
        raise HTTPException(status_code=503, detail="auth service unavailable") from exc

    existing = store.find_user_by_apple_sub(apple_sub)
    is_new = existing is None

    if is_new:
        user_id = str(uuid4())
        store.create_user_with_apple(user_id, apple_sub, display_name=body.full_name)
        log.info("new user created user_id=%s", user_id)
    else:
        user_id = str(existing["id"])
        log.info("existing user signed in user_id=%s", user_id)

    try:
        token = _issue_session_token(user_id, settings.jwt_secret)
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return AuthResponse(user_id=user_id, session_token=token, is_new_user=is_new)
