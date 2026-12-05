"""Session-backed CSRF tokens for every state-changing form."""

from __future__ import annotations

import secrets

from fastapi import Request

CSRF_SESSION_KEY = "csrf_token"
CSRF_FIELD_NAME = "csrf_token"


class CsrfFailure(Exception):
    """Raised when a POST arrives without a matching session token."""

    def __init__(self, message: str = "Your form session expired. Please try again."):
        super().__init__(message)
        self.message = message


def ensure_csrf_token(request: Request) -> str:
    """Return the session token, minting one on first use."""
    token = request.session.get(CSRF_SESSION_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        request.session[CSRF_SESSION_KEY] = token
    return token


def token_is_valid(request: Request, submitted: Optional[str] = None) -> bool:
    expected = request.session.get(CSRF_SESSION_KEY)
    candidate = submitted if submitted is not None else ""
    if not expected or not candidate:
        return False
    return secrets.compare_digest(str(expected), str(candidate))


async def csrf_protect(request: Request) -> None:
    """FastAPI dependency: reject a POST whose token does not match."""
    form = await request.form()
    submitted = form.get(CSRF_FIELD_NAME)
    if not token_is_valid(request, submitted if isinstance(submitted, str) else None):
        raise CsrfFailure()
