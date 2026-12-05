"""Shared household rules: expiry urgency, chore status and restock amounts.

Every screen (pantry badges, shopping list, dashboard counts, seed data) reads
these helpers so the rules exist exactly once.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

EXPIRING_WINDOW_DAYS = 7
DASHBOARD_LIST_LIMIT = 5

EXPIRED = "expired"
EXPIRING = "expiring"

OVERDUE = "overdue"
DUE = "due"
UPCOMING = "upcoming"


def today() -> dt.date:
    return dt.date.today()


def expiry_status(
    best_before_date: Optional[dt.date], reference_day: Optional[dt.date] = None
) -> Optional[str]:
    """``expired`` / ``expiring`` / ``None`` for a best-before date."""
    if best_before_date is None:
        return None
    reference_day = reference_day or today()
    if best_before_date < reference_day:
        return EXPIRED
    if best_before_date <= reference_day + dt.timedelta(days=EXPIRING_WINDOW_DAYS):
        return EXPIRING
    return None


def expiry_label(status: Optional[str]) -> Optional[str]:
    if status == EXPIRED:
        return "Expired"
    if status == EXPIRING:
        return "Expiring"
    return None


def chore_status(
    next_due_date: dt.date, reference_day: Optional[dt.date] = None
) -> str:
    reference_day = reference_day or today()
    if next_due_date < reference_day:
        return OVERDUE
    if next_due_date == reference_day:
        return DUE
    return UPCOMING


def chore_status_label(status: str) -> str:
    return {OVERDUE: "Overdue", DUE: "Due today", UPCOMING: "Upcoming"}[status]


def requires_restock(quantity_on_hand: int, minimum_stock: int) -> bool:
    return quantity_on_hand < minimum_stock


def suggested_amount(quantity_on_hand: int, minimum_stock: int) -> int:
    """Refill exactly to the minimum stock level."""
    return max(minimum_stock - quantity_on_hand, 0)
