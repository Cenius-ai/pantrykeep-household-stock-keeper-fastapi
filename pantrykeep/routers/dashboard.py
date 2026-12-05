"""Household dashboard: stock health and chores at a glance."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from ..db import get_session
from ..deps import require_user
from ..models import User
from ..queries import dashboard_summary
from ..web import render

router = APIRouter(dependencies=[Depends(require_user)])


@router.get("/dashboard")
def dashboard(
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    summary = dashboard_summary(session, user.id)
    return render(request, "dashboard.html", {"summary": summary})
