"""Template environment, flash messages and view helpers."""

from __future__ import annotations

import datetime as dt
from typing import Any, Optional

from fastapi import Request
from fastapi.templating import Jinja2Templates

from . import rules
from .config import BASE_DIR
from .csrf import ensure_csrf_token

templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))

FLASH_SESSION_KEY = "flashes"
RESERVED_CONTEXT = ("request", "current_user", "flashes", "csrf_token", "today")


def flash(request: Request, category: str, message: str) -> None:
    """Queue a banner message; reassigned so the signed cookie is rewritten."""
    pending = list(request.session.get(FLASH_SESSION_KEY, []))
    pending.append({"category": category, "message": message})
    request.session[FLASH_SESSION_KEY] = pending


def pop_flashes(request: Request) -> list[dict[str, str]]:
    return list(request.session.pop(FLASH_SESSION_KEY, []))


def human_date(value: Optional[dt.date], reference_day: Optional[dt.date] = None) -> str:
    if value is None:
        return "No date set"
    reference_day = reference_day or rules.today()
    delta = (value - reference_day).days
    if delta == 0:
        return "Today"
    if delta == 1:
        return "Tomorrow"
    if delta == -1:
        return "Yesterday"
    if -7 <= delta < 0:
        return f"{abs(delta)} days ago"
    if 1 < delta <= 7:
        return f"In {delta} days"
    return f"{value.day} {value:%b %Y}"


def human_datetime(
    value: Optional[dt.datetime], reference_day: Optional[dt.date] = None
) -> str:
    if value is None:
        return "Never"
    reference_day = reference_day or rules.today()
    day = value.date()
    time_part = value.strftime("%H:%M")
    if day == reference_day:
        return f"Today at {time_part}"
    if day == reference_day - dt.timedelta(days=1):
        return f"Yesterday at {time_part}"
    if 1 < (reference_day - day).days <= 7:
        return f"{(reference_day - day).days} days ago"
    return f"{day.day} {day:%b %Y}"


def quantity(value: Optional[int], unit: str = "") -> str:
    if value is None:
        return "—"
    formatted = f"{value:,}"
    return f"{formatted} {unit}".strip()


def render(
    request: Request,
    template_name: str,
    context: Optional[dict[str, Any]] = None,
    status_code: int = 200,
):
    """Render a template with the page chrome every screen expects."""
    payload: dict[str, Any] = dict(context or {})
    payload.update(
        {
            "request": request,
            "current_user": getattr(request.state, "current_user", None),
            "flashes": pop_flashes(request),
            "csrf_token": ensure_csrf_token(request),
            "today": rules.today(),
        }
    )
    return templates.TemplateResponse(
        request, template_name, payload, status_code=status_code
    )


templates.env.globals.update(
    expiry_status=rules.expiry_status,
    expiry_label=rules.expiry_label,
    chore_status=rules.chore_status,
    chore_status_label=rules.chore_status_label,
    requires_restock=rules.requires_restock,
    suggested_amount=rules.suggested_amount,
    human_date=human_date,
    human_datetime=human_datetime,
    quantity=quantity,
    expiring_window_days=rules.EXPIRING_WINDOW_DAYS,
)
