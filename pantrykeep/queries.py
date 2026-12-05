"""Read models for the pantry, shopping list, chores and dashboard."""

from __future__ import annotations

import datetime as dt
from typing import Optional

from sqlalchemy import func
from sqlmodel import Session, select

from . import rules
from .models import Chore, Product


def pantry_products(session: Session, user_id: int) -> list[Product]:
    """Dated items first (soonest), undated last, names breaking ties."""
    statement = (
        select(Product)
        .where(Product.user_id == user_id)
        .order_by(
            Product.best_before_date.is_(None),
            Product.best_before_date,
            func.lower(Product.name),
        )
    )
    return list(session.scalars(statement).all())


def shopping_products(session: Session, user_id: int) -> list[Product]:
    """Products sitting below their minimum stock level."""
    statement = (
        select(Product)
        .where(Product.user_id == user_id)
        .where(Product.quantity_on_hand < Product.minimum_stock)
        .order_by(func.lower(Product.name))
    )
    return list(session.scalars(statement).all())


def shopping_rows(session: Session, user_id: int) -> list[dict]:
    return [
        {
            "product": product,
            "suggested": rules.suggested_amount(
                product.quantity_on_hand, product.minimum_stock
            ),
            "urgency": rules.expiry_status(product.best_before_date),
        }
        for product in shopping_products(session, user_id)
    ]


def chores_by_due_date(session: Session, user_id: int) -> list[Chore]:
    statement = (
        select(Chore)
        .where(Chore.user_id == user_id)
        .order_by(Chore.next_due_date, func.lower(Chore.title))
    )
    return list(session.scalars(statement).all())


def dashboard_summary(
    session: Session, user_id: int, reference_day: Optional[dt.date] = None
) -> dict:
    reference_day = reference_day or rules.today()
    products = pantry_products(session, user_id)
    chores = chores_by_due_date(session, user_id)

    expired = [
        p
        for p in products
        if rules.expiry_status(p.best_before_date, reference_day) == rules.EXPIRED
    ]
    expiring = [
        p
        for p in products
        if rules.expiry_status(p.best_before_date, reference_day) == rules.EXPIRING
    ]
    below_minimum = [
        p for p in products if rules.requires_restock(p.quantity_on_hand, p.minimum_stock)
    ]
    dated_products = [p for p in products if p.best_before_date is not None]
    dated_products.sort(key=lambda p: (p.best_before_date, p.name.lower()))
    chores_due = [
        c
        for c in chores
        if rules.chore_status(c.next_due_date, reference_day) in (rules.OVERDUE, rules.DUE)
    ]
    overdue_chores = [
        c for c in chores if rules.chore_status(c.next_due_date, reference_day) == rules.OVERDUE
    ]

    return {
        "product_count": len(products),
        "below_minimum_count": len(below_minimum),
        "expired_count": len(expired),
        "expiring_count": len(expiring),
        "opened_count": len([p for p in products if p.opened]),
        "chores_due_count": len(chores_due),
        "chores_overdue_count": len(overdue_chores),
        "chore_count": len(chores),
        "next_expiring": dated_products[: rules.DASHBOARD_LIST_LIMIT],
        "next_chores": chores[: rules.DASHBOARD_LIST_LIMIT],
        "below_minimum": below_minimum[: rules.DASHBOARD_LIST_LIMIT],
    }
