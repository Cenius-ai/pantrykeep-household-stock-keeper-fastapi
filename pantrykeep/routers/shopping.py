"""Shopping list generated from minimum stock levels."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlmodel import Session

from ..db import get_session
from ..deps import require_user
from ..models import User
from ..queries import shopping_rows
from ..web import render

router = APIRouter(dependencies=[Depends(require_user)])


@router.get("/shopping-list")
def shopping_list(
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    rows = shopping_rows(session, user.id)
    return render(
        request,
        "shopping/list.html",
        {
            "rows": rows,
            "total_units": sum(row["suggested"] for row in rows),
        },
    )
