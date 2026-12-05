"""Recurring household chores with next-due dates."""

from __future__ import annotations

import datetime as dt

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from ..csrf import csrf_protect
from ..db import get_session
from ..deps import get_owned_chore, require_user
from ..forms import parse_required_text, parse_whole_number
from ..models import Chore, User, utcnow
from ..queries import chores_by_due_date
from ..web import flash, render

router = APIRouter(dependencies=[Depends(require_user)])


def _validate(title: str, frequency_days: str) -> tuple[dict, dict[str, str]]:
    errors: dict[str, str] = {}
    cleaned = {
        "title": parse_required_text(title, "title", errors, max_length=120),
        "frequency_days": parse_whole_number(
            frequency_days, "frequency_days", errors, minimum=1, label="frequency"
        ),
    }
    return cleaned, errors


@router.get("/chores")
def chores_list(
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    chores = chores_by_due_date(session, user.id)
    return render(request, "chores/list.html", {"chores": chores})


@router.get("/chores/new")
def chores_new(request: Request, user: User = Depends(require_user)):
    return render(
        request,
        "chores/form.html",
        {"chore": None, "form": {"title": "", "frequency_days": "7"}, "errors": {}},
    )


@router.post("/chores", dependencies=[Depends(csrf_protect)])
def chores_create(
    request: Request,
    title: str = Form(""),
    frequency_days: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    form = {"title": title, "frequency_days": frequency_days}
    cleaned, errors = _validate(title, frequency_days)
    if errors:
        return render(
            request,
            "chores/form.html",
            {"chore": None, "form": form, "errors": errors},
            status_code=400,
        )

    chore = Chore(
        user_id=user.id,
        title=cleaned["title"],
        frequency_days=cleaned["frequency_days"],
        next_due_date=dt.date.today() + dt.timedelta(days=cleaned["frequency_days"]),
    )
    session.add(chore)
    session.commit()
    flash(
        request,
        "success",
        f"{chore.title} scheduled — next due in {chore.frequency_days} days.",
    )
    return RedirectResponse("/chores", status_code=303)


@router.get("/chores/{chore_id}/edit")
def chores_edit(
    chore_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    chore = get_owned_chore(chore_id, user, session)
    return render(
        request,
        "chores/form.html",
        {
            "chore": chore,
            "form": {
                "title": chore.title,
                "frequency_days": str(chore.frequency_days),
            },
            "errors": {},
        },
    )


@router.post("/chores/{chore_id}/edit", dependencies=[Depends(csrf_protect)])
def chores_update(
    chore_id: int,
    request: Request,
    title: str = Form(""),
    frequency_days: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    chore = get_owned_chore(chore_id, user, session)
    form = {"title": title, "frequency_days": frequency_days}
    cleaned, errors = _validate(title, frequency_days)
    if errors:
        return render(
            request,
            "chores/form.html",
            {"chore": chore, "form": form, "errors": errors},
            status_code=400,
        )

    chore.title = cleaned["title"]
    chore.frequency_days = cleaned["frequency_days"]
    session.add(chore)
    session.commit()
    flash(request, "success", f"{chore.title} updated.")
    return RedirectResponse("/chores", status_code=303)


@router.post("/chores/{chore_id}/complete", dependencies=[Depends(csrf_protect)])
def chores_complete(
    chore_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    chore = get_owned_chore(chore_id, user, session)
    chore.last_completed_at = utcnow()
    # Advance from today, not from the old due date: skipping a chore must not
    # leave a backlog of instantly-overdue items.
    chore.next_due_date = dt.date.today() + dt.timedelta(days=chore.frequency_days)
    session.add(chore)
    session.commit()
    flash(
        request,
        "success",
        f"{chore.title} done — next due {chore.next_due_date.strftime('%a %d %b')}.",
    )
    return RedirectResponse("/chores", status_code=303)


@router.post("/chores/{chore_id}/delete", dependencies=[Depends(csrf_protect)])
def chores_delete(
    chore_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    chore = get_owned_chore(chore_id, user, session)
    title = chore.title
    session.delete(chore)
    session.commit()
    flash(request, "success", f"{title} removed from your chore list.")
    return RedirectResponse("/chores", status_code=303)
