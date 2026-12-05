"""Idempotent demo data for Pantrykeep.

Runs on the normal boot path (and via ``python3 -m seed``). It never starts the
HTTP server and never duplicates rows: the demo household is only created when
its account is missing.
"""

from __future__ import annotations

import datetime as dt
from typing import Optional

from sqlmodel import Session, select

from .config import DATABASE_URL
from .db import create_db_and_tables, engine
from .models import Chore, Product, User, utcnow
from .security import hash_password

DEMO_DISPLAY_NAME = "Cenius Household"
DEMO_EMAIL = "cenius@cenius.ai"
DEMO_PASSWORD = "cenius"


def _day(offset: int) -> dt.date:
    return dt.date.today() + dt.timedelta(days=offset)


def _product_rows() -> list[dict]:
    """Twelve pantry items covering expired, expiring, undated and opened."""
    return [
        {
            "name": "Whole Milk",
            "category": "Dairy",
            "quantity_on_hand": 2,
            "unit": "L",
            "minimum_stock": 2,
            "best_before_date": _day(3),
            "opened": True,
        },
        {
            "name": "Greek Yoghurt",
            "category": "Dairy",
            "quantity_on_hand": 1,
            "unit": "pcs",
            "minimum_stock": 2,
            "best_before_date": _day(-4),
            "opened": False,
        },
        {
            "name": "Free-range Eggs",
            "category": "Dairy",
            "quantity_on_hand": 6,
            "unit": "pcs",
            "minimum_stock": 6,
            "best_before_date": _day(12),
            "opened": False,
        },
        {
            "name": "Sourdough Bread",
            "category": "Bakery",
            "quantity_on_hand": 1,
            "unit": "pcs",
            "minimum_stock": 1,
            "best_before_date": _day(-1),
            "opened": True,
        },
        {
            "name": "Basmati Rice",
            "category": "Grains & pasta",
            "quantity_on_hand": 1500,
            "unit": "g",
            "minimum_stock": 500,
            "best_before_date": None,
            "opened": False,
        },
        {
            "name": "Extra Virgin Olive Oil",
            "category": "Oils & vinegars",
            "quantity_on_hand": 1,
            "unit": "bottle",
            "minimum_stock": 1,
            "best_before_date": _day(45),
            "opened": True,
        },
        {
            "name": "Chickpeas",
            "category": "Tins & jars",
            "quantity_on_hand": 0,
            "unit": "tin",
            "minimum_stock": 3,
            "best_before_date": None,
            "opened": False,
        },
        {
            "name": "Chopped Tomatoes",
            "category": "Tins & jars",
            "quantity_on_hand": 2,
            "unit": "tin",
            "minimum_stock": 4,
            "best_before_date": _day(210),
            "opened": False,
        },
        {
            "name": "Baby Spinach",
            "category": "Produce",
            "quantity_on_hand": 1,
            "unit": "bag",
            "minimum_stock": 1,
            "best_before_date": _day(2),
            "opened": False,
        },
        {
            "name": "Coffee Beans",
            "category": "Drinks",
            "quantity_on_hand": 250,
            "unit": "g",
            "minimum_stock": 250,
            "best_before_date": _day(25),
            "opened": True,
        },
        {
            "name": "Cornflakes",
            "category": "Cereals",
            "quantity_on_hand": 1,
            "unit": "pack",
            "minimum_stock": 1,
            "best_before_date": _day(7),
            "opened": False,
        },
        {
            "name": "Dishwasher Salt",
            "category": "Household",
            "quantity_on_hand": 1,
            "unit": "kg",
            "minimum_stock": 1,
            "best_before_date": None,
            "opened": False,
        },
        {
            "name": "Oat Milk",
            "category": "Dairy",
            "quantity_on_hand": 3,
            "unit": "L",
            "minimum_stock": 2,
            "best_before_date": _day(30),
            "opened": False,
        },
    ]


def _chore_rows() -> list[dict]:
    """Six chores spanning overdue, due today and upcoming."""
    return [
        {
            "title": "Water the plants",
            "frequency_days": 3,
            "next_due_date": _day(-2),
            "last_completed_at": utcnow() - dt.timedelta(days=5),
        },
        {
            "title": "Change the bed linen",
            "frequency_days": 7,
            "next_due_date": _day(-1),
            "last_completed_at": utcnow() - dt.timedelta(days=8),
        },
        {
            "title": "Empty the kitchen bin",
            "frequency_days": 2,
            "next_due_date": _day(0),
            "last_completed_at": utcnow() - dt.timedelta(days=2),
        },
        {
            "title": "Clean the bathroom",
            "frequency_days": 7,
            "next_due_date": _day(4),
            "last_completed_at": utcnow() - dt.timedelta(days=3),
        },
        {
            "title": "Mow the lawn",
            "frequency_days": 14,
            "next_due_date": _day(9),
            "last_completed_at": utcnow() - dt.timedelta(days=5),
        },
        {
            "title": "Descale the kettle",
            "frequency_days": 30,
            "next_due_date": _day(12),
            "last_completed_at": utcnow() - dt.timedelta(days=18),
        },
    ]


def ensure_demo_user(session: Optional[Session] = None) -> bool:
    """Create the demo household once. Returns True when rows were inserted."""
    own_session = session is None
    session = session or Session(engine)
    try:
        existing = session.scalars(select(User).where(User.email == DEMO_EMAIL)).first()
        if existing is not None:
            return False

        demo_user = User(
            display_name=DEMO_DISPLAY_NAME,
            email=DEMO_EMAIL,
            password_hash=hash_password(DEMO_PASSWORD),
        )
        session.add(demo_user)
        session.commit()
        session.refresh(demo_user)

        for row in _product_rows():
            session.add(Product(user_id=demo_user.id, **row))
        for row in _chore_rows():
            session.add(Chore(user_id=demo_user.id, **row))
        session.commit()
        return True
    finally:
        if own_session:
            session.close()


def ensure_seed_data() -> bool:
    """Boot-path entry point: make sure the schema and demo dataset exist."""
    create_db_and_tables()
    return ensure_demo_user()


def main() -> int:
    created = ensure_seed_data()
    destination = DATABASE_URL.split("sqlite:///")[-1] or DATABASE_URL
    if created:
        print(f"Seeded the demo household ({DEMO_EMAIL}) into {destination}.")
        print("The demo password is shown on the sign-in page.")
    else:
        print(f"Demo household already present in {destination}; nothing to seed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
