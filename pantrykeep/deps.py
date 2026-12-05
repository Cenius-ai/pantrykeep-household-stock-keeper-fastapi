"""Authentication dependencies and owner-scoped lookups."""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, HTTPException, Request
from sqlmodel import Session

from .db import get_session
from .models import Chore, Product, User

SESSION_USER_KEY = "user_id"


class RedirectToLogin(Exception):
    """Raised by the guard so anonymous visitors land on /login."""

    def __init__(self, next_path: str = "/"):
        super().__init__("sign in required")
        self.next_path = next_path


def load_current_user(request: Request, session: Session) -> Optional[User]:
    user_id = request.session.get(SESSION_USER_KEY)
    if not user_id:
        return None
    user = session.get(User, user_id)
    if user is None:
        request.session.pop(SESSION_USER_KEY, None)
    return user


def require_user(
    request: Request, session: Session = Depends(get_session)
) -> User:
    """Guard every household route; anonymous visitors are redirected."""
    user = load_current_user(request, session)
    if user is None:
        raise RedirectToLogin(request.url.path)
    request.state.current_user = user
    return user


def get_owned_product(product_id: int, user: User, session: Session) -> Product:
    product = session.get(Product, product_id)
    if product is None or product.user_id != user.id:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


def get_owned_chore(chore_id: int, user: User, session: Session) -> Chore:
    chore = session.get(Chore, chore_id)
    if chore is None or chore.user_id != user.id:
        raise HTTPException(status_code=404, detail="Chore not found")
    return chore
