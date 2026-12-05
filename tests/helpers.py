"""Small test helpers: sign in, register, create records, read the dashboard."""

from __future__ import annotations

import os
import re
import uuid

# Never a real credential: a clearly-marked, non-production value used only by
# the test suite, overridable from the environment.
TEST_PASSWORD = os.environ.get("PANTRYKEEP_TEST_PASSWORD", "cenius-dev-6a1f39d0c4b78e25")

from fastapi.testclient import TestClient

CSRF_RE = re.compile(r'name="csrf_token" value="([^"]+)"')


def csrf_from(response) -> str:
    match = CSRF_RE.search(response.text)
    assert match is not None, "expected a csrf_token input in the rendered form"
    return match.group(1)


def csrf_token_for(client: TestClient, path: str) -> str:
    return csrf_from(client.get(path))


def sign_in(
    client: TestClient,
    email: str = "cenius@cenius.ai",
    password: str = "cenius",
    follow_redirects: bool = False,
):
    page = client.get("/login")
    return client.post(
        "/login",
        data={
            "csrf_token": csrf_from(page),
            "email": email,
            "password": password,
            "next": "/dashboard",
        },
        follow_redirects=follow_redirects,
    )


def unique_email(prefix: str = "household") -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}@example.com"


def register_household(
    client: TestClient,
    email: str | None = None,
    password: str = TEST_PASSWORD,
    display_name: str = "Test Household",
):
    email = email or unique_email()
    page = client.get("/register")
    response = client.post(
        "/register",
        data={
            "csrf_token": csrf_from(page),
            "display_name": display_name,
            "email": email,
            "password": password,
        },
        follow_redirects=False,
    )
    return response, email, password


def create_product(
    client: TestClient,
    name: str,
    category: str = "Test",
    unit: str = "pcs",
    quantity_on_hand: int = 1,
    minimum_stock: int = 0,
    best_before_date: str = "",
):
    token = csrf_token_for(client, "/pantry/new")
    return client.post(
        "/pantry",
        data={
            "csrf_token": token,
            "name": name,
            "category": category,
            "unit": unit,
            "quantity_on_hand": str(quantity_on_hand),
            "minimum_stock": str(minimum_stock),
            "best_before_date": best_before_date,
        },
        follow_redirects=False,
    )


def create_chore(client: TestClient, title: str, frequency_days: int = 7):
    token = csrf_token_for(client, "/chores/new")
    return client.post(
        "/chores",
        data={
            "csrf_token": token,
            "title": title,
            "frequency_days": str(frequency_days),
        },
        follow_redirects=False,
    )


def form_token(client: TestClient, path: str = "/pantry") -> str:
    return csrf_token_for(client, path)


def table_body(html: str) -> str:
    """Only the rendered rows, so flash text cannot fake a table match."""
    start = html.find("<tbody>")
    if start == -1:
        return ""
    end = html.find("</tbody>", start)
    return html[start:end]


def tile_value(html: str, label: str) -> int:
    """Read a dashboard stat tile by its label."""
    pattern = (
        r'<span class="tile__label">' + re.escape(label) + r"</span>\s*"
        r'<span class="tile__value">(\d+)</span>'
    )
    match = re.search(pattern, html)
    assert match is not None, f"dashboard tile {label!r} not found"
    return int(match.group(1))
