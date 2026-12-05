"""Register, sign in and sign out."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session, select

from ..csrf import csrf_protect
from ..db import get_session
from ..deps import SESSION_USER_KEY, load_current_user, require_user
from ..forms import parse_email
from ..models import User
from ..ratelimit import clear_failures, is_locked_out, record_failure
from ..security import hash_password, verify_password
from ..web import flash, render

router = APIRouter()

MIN_PASSWORD_LENGTH = 8
SAFE_FALLBACK_PATH = "/dashboard"
INVALID_CREDENTIALS = "Email or password is incorrect."
LOCKED_OUT = "Too many sign-in attempts. Wait a few minutes and try again."


def _client_ip(request: Request) -> str:
    return request.client.host if request.client else "unknown"


def _safe_next(next_path: str) -> str:
    """Only allow same-origin relative redirects after sign in."""
    if next_path.startswith("/") and not next_path.startswith("//"):
        return next_path
    return SAFE_FALLBACK_PATH


@router.get("/login")
def login_page(
    request: Request,
    next_path: str = Query("", alias="next"),
    session: Session = Depends(get_session),
):
    if load_current_user(request, session) is not None:
        return RedirectResponse(SAFE_FALLBACK_PATH, status_code=303)
    return render(
        request,
        "auth/login.html",
        {"form": {"email": ""}, "next_path": _safe_next(next_path), "errors": {}},
    )


@router.post("/login", dependencies=[Depends(csrf_protect)])
def login_submit(
    request: Request,
    email: str = Form(""),
    password: str = Form(""),
    next_path: str = Form("", alias="next"),
    session: Session = Depends(get_session),
):
    email = (email or "").strip().lower()
    errors: dict[str, str] = {}
    if not email:
        errors["email"] = "Enter your email address."
    if not password:
        errors["password"] = "Enter your password."

    client_ip = _client_ip(request)
    user = None
    if not errors:
        if is_locked_out(client_ip, email):
            errors["form"] = LOCKED_OUT
        else:
            user = session.scalars(select(User).where(User.email == email)).first()
            if user is None or not verify_password(password, user.password_hash):
                # One message for both cases: never reveal which half was wrong.
                record_failure(client_ip, email)
                errors["form"] = INVALID_CREDENTIALS

    if errors:
        return render(
            request,
            "auth/login.html",
            {
                "form": {"email": email},
                "errors": errors,
                "next_path": _safe_next(next_path),
            },
            status_code=400,
        )

    clear_failures(client_ip, email)
    request.session.clear()
    request.session[SESSION_USER_KEY] = user.id
    flash(request, "success", f"Welcome back, {user.display_name}.")
    return RedirectResponse(_safe_next(next_path), status_code=303)


@router.get("/register")
def register_page(request: Request, session: Session = Depends(get_session)):
    if load_current_user(request, session) is not None:
        return RedirectResponse(SAFE_FALLBACK_PATH, status_code=303)
    return render(
        request,
        "auth/register.html",
        {"form": {"display_name": "", "email": ""}, "errors": {}},
    )


@router.post("/register", dependencies=[Depends(csrf_protect)])
def register_submit(
    request: Request,
    display_name: str = Form(""),
    email: str = Form(""),
    password: str = Form(""),
    session: Session = Depends(get_session),
):
    display_name = (display_name or "").strip()
    errors: dict[str, str] = {}
    if len(display_name) < 2:
        errors["display_name"] = (
            "Tell us what to call your household (2 characters or more)."
        )
    elif len(display_name) > 120:
        errors["display_name"] = "Please keep the display name under 120 characters."

    email = parse_email(email, "email", errors)

    if len(password or "") < MIN_PASSWORD_LENGTH:
        errors["password"] = (
            f"Use at least {MIN_PASSWORD_LENGTH} characters for your password."
        )

    if "email" not in errors:
        existing = session.scalars(select(User).where(User.email == email)).first()
        if existing is not None:
            errors["email"] = "That email already has a Pantrykeep account."

    if errors:
        return render(
            request,
            "auth/register.html",
            {"form": {"display_name": display_name, "email": email}, "errors": errors},
            status_code=400,
        )

    user = User(
        display_name=display_name,
        email=email,
        password_hash=hash_password(password),
    )
    session.add(user)
    session.commit()
    session.refresh(user)

    request.session.clear()
    request.session[SESSION_USER_KEY] = user.id
    flash(
        request,
        "success",
        f"Your household is ready, {user.display_name}. Add your first pantry item.",
    )
    return RedirectResponse(SAFE_FALLBACK_PATH, status_code=303)


@router.post("/logout", dependencies=[Depends(csrf_protect)])
def logout(request: Request, user: User = Depends(require_user)):
    request.session.clear()
    flash(request, "success", "You are signed out.")
    return RedirectResponse("/login", status_code=303)
