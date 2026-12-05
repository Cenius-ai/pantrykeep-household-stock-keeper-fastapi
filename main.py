"""Pantrykeep — household stock, shopping list and chores.

The FastAPI application object lives here at module level so the documented
launch command works verbatim:

    uvicorn main:app --host 0.0.0.0 --port "${PORT:-8000}"
"""

from __future__ import annotations

import contextlib
import logging
from urllib.parse import quote

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.sessions import SessionMiddleware
from sqlmodel import Session

from pantrykeep.config import (
    BASE_DIR,
    DEV_SECRET_IN_USE,
    SECRET_KEY,
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
)
from pantrykeep.csrf import CsrfFailure
from pantrykeep.db import create_db_and_tables, get_session
from pantrykeep.deps import RedirectToLogin, load_current_user
from pantrykeep.seed import ensure_seed_data
from pantrykeep.routers import auth, chores, dashboard, pantry, shopping
from pantrykeep.web import flash, render

logger = logging.getLogger("pantrykeep")

SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": (
        "default-src 'self'; "
        "base-uri 'self'; "
        "form-action 'self'; "
        "frame-ancestors 'none'; "
        "img-src 'self' data:; "
        "font-src 'self'; "
        "style-src 'self'; "
        "script-src 'self'"
    ),
}


@contextlib.asynccontextmanager
async def lifespan(_app: FastAPI):
    """Create the schema and seed the demo household on every boot path."""
    create_db_and_tables()
    created = ensure_seed_data()
    if created:
        logger.info("Seeded the demo household into the pantrykeep database.")
    if DEV_SECRET_IN_USE:
        logger.warning(
            "PANTRYKEEP_SECRET_KEY is not set; using the development session key. "
            "Run install.sh or set PANTRYKEEP_SECRET_KEY before deploying."
        )
    yield


app = FastAPI(
    title="Pantrykeep Household Stock Keeper",
    description="Household stock keeper: pantry quantities, shopping list and chores.",
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url=None,
)

app.add_middleware(
    SessionMiddleware,
    secret_key=SECRET_KEY,
    session_cookie=SESSION_COOKIE_NAME,
    max_age=SESSION_MAX_AGE_SECONDS,
    same_site="lax",
    https_only=False,  # the app is served over plain HTTP locally
)


@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    for header, value in SECURITY_HEADERS.items():
        response.headers.setdefault(header, value)
    return response


app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")


@app.get("/")
def index(request: Request, session: Session = Depends(get_session)):
    if load_current_user(request, session) is not None:
        return RedirectResponse("/dashboard", status_code=303)
    return RedirectResponse("/login", status_code=303)


@app.get("/health")
def health():
    return JSONResponse({"status": "ok"})


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(pantry.router)
app.include_router(shopping.router)
app.include_router(chores.router)


@app.exception_handler(RedirectToLogin)
async def handle_login_required(request: Request, exc: RedirectToLogin):
    flash(request, "error", "Please sign in to continue.")
    target = "/login"
    if exc.next_path and exc.next_path != "/":
        target = f"/login?next={quote(exc.next_path, safe='/')}"
    return RedirectResponse(target, status_code=303)


@app.exception_handler(CsrfFailure)
async def handle_csrf_failure(request: Request, exc: CsrfFailure):
    logger.warning("csrf token rejected for %s %s", request.method, request.url.path)
    return render(
        request,
        "error.html",
        {
            "code": 400,
            "title": "This form expired",
            "message": str(exc),
            "back_link": {"href": "/dashboard", "label": "Back to the dashboard"},
        },
        status_code=400,
    )


@app.exception_handler(StarletteHTTPException)
async def handle_http_error(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        return render(
            request,
            "error.html",
            {
                "code": 404,
                "title": "Nothing here",
                "message": "That page, product or chore does not exist in this household.",
                "back_link": {"href": "/dashboard", "label": "Back to the dashboard"},
            },
            status_code=404,
        )
    return render(
        request,
        "error.html",
        {
            "code": exc.status_code,
            "title": "That request was not allowed",
            "message": "Please go back and try again.",
            "back_link": {"href": "/dashboard", "label": "Back to the dashboard"},
        },
        status_code=exc.status_code,
    )


@app.exception_handler(Exception)
async def handle_unexpected_error(request: Request, exc: Exception):
    logger.exception("unhandled error on %s %s", request.method, request.url.path)
    return render(
        request,
        "error.html",
        {
            "code": 500,
            "title": "Something went wrong",
            "message": "The page could not be rendered. Please try again.",
            "back_link": {"href": "/dashboard", "label": "Back to the dashboard"},
        },
        status_code=500,
    )
