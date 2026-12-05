"""SQLModel tables for Pantrykeep.

Annotations stay plain (no ``from __future__ import annotations``) because
SQLModel resolves them at class-creation time.
"""

import datetime as dt
from typing import Optional

from sqlmodel import Field, SQLModel


def utcnow() -> dt.datetime:
    """Naive UTC timestamp, which is what SQLite stores cleanly."""
    return dt.datetime.now(dt.timezone.utc).replace(tzinfo=None)


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    display_name: str = Field(max_length=120)
    email: str = Field(index=True, unique=True, max_length=254)
    password_hash: str = Field(max_length=255)
    created_at: dt.datetime = Field(default_factory=utcnow)


class Product(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    name: str = Field(max_length=120)
    category: str = Field(max_length=80)
    quantity_on_hand: int = Field(default=0, ge=0)
    unit: str = Field(max_length=24)
    minimum_stock: int = Field(default=0, ge=0)
    best_before_date: Optional[dt.date] = Field(default=None)
    opened: bool = Field(default=False)


class Chore(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    title: str = Field(max_length=120)
    frequency_days: int = Field(default=7, ge=1)
    next_due_date: dt.date
    last_completed_at: Optional[dt.datetime] = Field(default=None)
