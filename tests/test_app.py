"""End-to-end tests for Pantrykeep: auth, CSRF, pantry stock, shopping, chores."""

from __future__ import annotations

import datetime as dt
import re

import pytest
from sqlmodel import Session, select

from helpers import (
    create_chore,
    create_product,
    csrf_from,
    csrf_token_for,
    form_token,
    register_household,
    sign_in,
    table_body,
    tile_value,
    unique_email,
)
from pantrykeep import rules
from pantrykeep.db import engine
from pantrykeep.models import Chore


# --------------------------------------------------------------------------- #
# Shared rules
# --------------------------------------------------------------------------- #


def test_expiry_rules_badge_expired_and_expiring_only():
    reference = dt.date(2025, 1, 10)
    assert rules.expiry_status(dt.date(2025, 1, 9), reference) == rules.EXPIRED
    assert rules.expiry_status(dt.date(2025, 1, 15), reference) == rules.EXPIRING
    assert rules.expiry_status(dt.date(2025, 1, 17), reference) == rules.EXPIRING
    assert rules.expiry_status(dt.date(2025, 1, 18), reference) is None
    assert rules.expiry_status(None, reference) is None
    assert rules.expiry_label(rules.EXPIRED) == "Expired"
    assert rules.expiry_label(None) is None


def test_chore_status_rules_match_the_plan():
    reference = dt.date(2025, 1, 10)
    assert rules.chore_status(dt.date(2025, 1, 1), reference) == rules.OVERDUE
    assert rules.chore_status(dt.date(2025, 1, 10), reference) == rules.DUE
    assert rules.chore_status(dt.date(2025, 1, 20), reference) == rules.UPCOMING
    assert rules.chore_status_label(rules.DUE) == "Due today"


def test_suggested_amount_refills_exactly_to_minimum():
    assert rules.suggested_amount(2, 5) == 3
    assert rules.suggested_amount(0, 3) == 3
    assert rules.suggested_amount(4, 1) == 0
    assert rules.requires_restock(2, 5) is True
    assert rules.requires_restock(4, 1) is False


# --------------------------------------------------------------------------- #
# Auth and route protection
# --------------------------------------------------------------------------- #


def test_root_redirects_anonymous_visitors_to_login(client):
    response = client.get("/", follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"


@pytest.mark.parametrize(
    "path", ["/dashboard", "/pantry", "/pantry/new", "/shopping-list", "/chores", "/chores/new"]
)
def test_household_pages_require_sign_in(client, path):
    response = client.get(path, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"].startswith("/login")

    page = client.get(path, follow_redirects=True)
    assert page.status_code == 200
    assert "Sign in to your household" in page.text
    assert "Please sign in to continue." in page.text


PRODUCT_NAME = "Pantrykeep Household Stock Keeper"


def test_product_name_is_used_across_the_app(client):
    login_page = client.get("/login")
    assert PRODUCT_NAME in login_page.text
    assert f"<title>Sign in · {PRODUCT_NAME}</title>" in login_page.text

    sign_in(client)
    dashboard = client.get("/dashboard")
    assert PRODUCT_NAME in dashboard.text
    assert f"<title>Dashboard · {PRODUCT_NAME}</title>" in dashboard.text
    assert '<meta name="application-name" content="' + PRODUCT_NAME + '">' in dashboard.text

    import main as pantrykeep_app

    assert pantrykeep_app.app.title == PRODUCT_NAME


def test_login_page_shows_demo_hint_and_csrf_token(client):
    page = client.get("/login")
    assert page.status_code == 200
    assert "cenius@cenius.ai / cenius" in page.text
    assert 'name="csrf_token" value="' in page.text
    assert "/static/style.css" in page.text


def test_demo_login_opens_the_seeded_dashboard(client):
    response = sign_in(client)
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"

    page = client.get("/dashboard")
    assert page.status_code == 200
    assert "Cenius Household" in page.text
    assert tile_value(page.text, "Products") >= 6
    assert tile_value(page.text, "Expired") >= 1
    assert tile_value(page.text, "Expiring") >= 1
    assert tile_value(page.text, "Chores due") >= 1


def test_wrong_password_is_non_enumerating(client):
    response = sign_in(client, password="definitely-wrong")
    assert response.status_code == 400
    assert "Email or password is incorrect." in response.text
    assert client.get("/dashboard", follow_redirects=False).status_code == 303


def test_unknown_email_uses_the_same_message(client):
    response = sign_in(client, email=unique_email("nobody"))
    assert response.status_code == 400
    assert "Email or password is incorrect." in response.text


def test_registration_auto_logs_in_and_rejects_duplicate_email(client, fresh_client):
    response, email, _ = register_household(client)
    assert response.status_code == 303
    assert response.headers["location"] == "/dashboard"

    page = client.get("/dashboard")
    assert page.status_code == 200
    assert "Your pantry is empty" in page.text

    duplicate, _, _ = register_household(fresh_client, email=email)
    assert duplicate.status_code == 400
    assert "That email already has a Pantrykeep account." in duplicate.text
    assert fresh_client.get("/dashboard", follow_redirects=False).status_code == 303


def test_registration_validation_keeps_entered_values(client):
    page = client.get("/register")
    response = client.post(
        "/register",
        data={
            "csrf_token": csrf_from(page),
            "display_name": "A",
            "email": "not-an-email",
            "password": "short",
        },
        follow_redirects=False,
    )
    assert response.status_code == 400
    assert "Tell us what to call your household" in response.text
    assert "Enter a valid email address." in response.text
    assert "Use at least 8 characters" in response.text
    assert 'value="not-an-email"' in response.text


def test_logout_clears_the_session(client):
    sign_in(client)
    token = csrf_token_for(client, "/dashboard")
    response = client.post("/logout", data={"csrf_token": token}, follow_redirects=False)
    assert response.status_code == 303
    assert response.headers["location"] == "/login"

    page = client.get("/login")
    assert "You are signed out." in page.text
    assert client.get("/dashboard", follow_redirects=False).status_code == 303


# --------------------------------------------------------------------------- #
# CSRF protection
# --------------------------------------------------------------------------- #


def test_post_without_csrf_token_is_rejected_and_changes_nothing(client):
    sign_in(client)
    response = client.post(
        "/pantry",
        data={
            "name": "Forged Product",
            "category": "Test",
            "unit": "pcs",
            "quantity_on_hand": "1",
            "minimum_stock": "0",
            "best_before_date": "",
        },
        follow_redirects=False,
    )
    assert response.status_code == 400
    assert "This form expired" in response.text
    assert "Forged Product" not in client.get("/pantry").text


def test_post_with_wrong_csrf_token_is_rejected(client):
    sign_in(client)
    response = client.post(
        "/chores",
        data={"csrf_token": "not-the-session-token", "title": "Forged chore", "frequency_days": "3"},
        follow_redirects=False,
    )
    assert response.status_code == 400
    assert "Forged chore" not in client.get("/chores").text


def test_every_rendered_post_form_carries_the_token(client):
    sign_in(client)
    for path in ("/dashboard", "/pantry", "/chores", "/pantry/new", "/chores/new"):
        html = client.get(path).text
        token = re.search(r'name="csrf_token" value="([^"]+)"', html)
        assert token is not None, f"{path} renders a POST form without a token"
        assert len(token.group(1)) >= 20


# --------------------------------------------------------------------------- #
# Pantry CRUD
# --------------------------------------------------------------------------- #


def test_product_create_edit_and_delete_roundtrip(client):
    register_household(client)
    created = create_product(client, "Oat Milk", category="Dairy", unit="L", quantity_on_hand=2, minimum_stock=3)
    assert created.status_code == 303

    listing = client.get("/pantry")
    assert "Oat Milk" in listing.text
    assert "Below minimum" in listing.text

    match = re.search(r'href="/pantry/(\d+)/edit">\s*Oat Milk', listing.text)
    assert match is not None
    product_id = match.group(1)

    edit_page = client.get(f"/pantry/{product_id}/edit")
    assert edit_page.status_code == 200
    assert 'value="Oat Milk"' in edit_page.text

    updated = client.post(
        f"/pantry/{product_id}/edit",
        data={
            "csrf_token": csrf_from(edit_page),
            "name": "Oat Milk Barista",
            "category": "Dairy",
            "unit": "L",
            "quantity_on_hand": "6",
            "minimum_stock": "2",
            "best_before_date": "",
        },
        follow_redirects=False,
    )
    assert updated.status_code == 303
    assert "Oat Milk Barista" in client.get("/pantry").text

    token = form_token(client, "/pantry")
    deleted = client.post(
        f"/pantry/{product_id}/delete", data={"csrf_token": token}, follow_redirects=False
    )
    assert deleted.status_code == 303
    assert f'href="/pantry/{product_id}/edit"' not in client.get("/pantry").text


def test_pantry_orders_dated_first_and_undated_last(client):
    register_household(client)
    today = dt.date.today()
    create_product(
        client, "Salt Block", best_before_date="", quantity_on_hand=1, minimum_stock=0
    )
    create_product(
        client,
        "Zucchini Relish",
        best_before_date=(today + dt.timedelta(days=40)).isoformat(),
        quantity_on_hand=1,
    )
    create_product(
        client,
        "Approaching Cake",
        best_before_date=(today + dt.timedelta(days=3)).isoformat(),
        quantity_on_hand=1,
    )
    create_product(
        client,
        "Alphabet Soup",
        best_before_date=(today + dt.timedelta(days=3)).isoformat(),
        quantity_on_hand=1,
    )

    rows = table_body(client.get("/pantry").text)
    positions = {
        name: rows.index(name)
        for name in ("Approaching Cake", "Alphabet Soup", "Zucchini Relish", "Salt Block")
    }
    # Same best-before date -> name breaks the tie; undated items come last.
    assert positions["Alphabet Soup"] < positions["Approaching Cake"]
    assert positions["Approaching Cake"] < positions["Zucchini Relish"]
    assert positions["Zucchini Relish"] < positions["Salt Block"]


def test_product_form_validation_reports_inline_errors(client):
    register_household(client)
    page = client.get("/pantry/new")
    response = client.post(
        "/pantry",
        data={
            "csrf_token": csrf_from(page),
            "name": "",
            "category": "",
            "unit": "",
            "quantity_on_hand": "-2",
            "minimum_stock": "many",
            "best_before_date": "31/12/2025",
        },
        follow_redirects=False,
    )
    assert response.status_code == 400
    assert "This field is required." in response.text
    assert "quantity on hand must be 0 or more" in response.text
    assert "minimum stock must be a whole number" in response.text
    assert "YYYY-MM-DD" in response.text
    # Values are preserved for the next attempt.
    assert 'value="-2"' in response.text
    assert 'value="31/12/2025"' in response.text


def test_product_expiring_badge_on_the_pantry_table(client):
    register_household(client)
    soon = (dt.date.today() + dt.timedelta(days=3)).isoformat()
    create_product(client, "Oat Milk", category="Dairy", unit="L", quantity_on_hand=2, minimum_stock=3, best_before_date=soon)
    html = client.get("/pantry").text
    assert "Expiring" in html
    assert "class=\"badge badge--expiring\"" in html


# --------------------------------------------------------------------------- #
# Consume / open
# --------------------------------------------------------------------------- #


def _product_id(client, name: str) -> str:
    html = client.get("/pantry").text
    match = re.search(r'href="/pantry/(\d+)/edit">\s*' + re.escape(name), html)
    assert match is not None, f"{name} is not on the pantry page"
    return match.group(1)


def test_consume_lowers_stock_and_rejects_overdraw(client):
    register_household(client)
    create_product(client, "Chopped Tomatoes", unit="tin", quantity_on_hand=4, minimum_stock=1)
    product_id = _product_id(client, "Chopped Tomatoes")

    token = form_token(client, "/pantry")
    response = client.post(
        f"/pantry/{product_id}/consume",
        data={"csrf_token": token, "amount": "2"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    pantry = client.get("/pantry").text
    assert "2 tin" in pantry
    assert "4 tin" not in pantry

    too_much = client.post(
        f"/pantry/{product_id}/consume",
        data={"csrf_token": token, "amount": "3"},
        follow_redirects=True,
    )
    assert too_much.status_code == 200
    assert "cannot consume 3" in too_much.text
    assert "2 tin" in too_much.text


def test_consume_rejects_zero_and_non_integers(client):
    register_household(client)
    create_product(client, "Basmati Rice", unit="g", quantity_on_hand=500, minimum_stock=100)
    product_id = _product_id(client, "Basmati Rice")
    token = form_token(client, "/pantry")

    for bad_amount, expected in (("0", "Consume at least 1 unit."), ("abc", "whole number")):
        response = client.post(
            f"/pantry/{product_id}/consume",
            data={"csrf_token": token, "amount": bad_amount},
            follow_redirects=True,
        )
        assert expected in response.text
        assert "500 g" in response.text


def test_open_flags_product_without_changing_quantity(client):
    register_household(client)
    create_product(client, "Olive Oil", unit="bottle", quantity_on_hand=1, minimum_stock=0)
    product_id = _product_id(client, "Olive Oil")
    token = form_token(client, "/pantry")

    response = client.post(
        f"/pantry/{product_id}/open", data={"csrf_token": token}, follow_redirects=True
    )
    assert response.status_code == 200
    assert "marked as opened" in response.text
    assert "Opened" in response.text
    assert "1 bottle" in response.text


def test_zero_stock_blocks_consume_and_open(client):
    register_household(client)
    create_product(client, "Chickpeas", unit="tin", quantity_on_hand=0, minimum_stock=3)
    product_id = _product_id(client, "Chickpeas")
    token = form_token(client, "/pantry")

    consumed = client.post(
        f"/pantry/{product_id}/consume",
        data={"csrf_token": token, "amount": "1"},
        follow_redirects=True,
    )
    assert "already out of stock" in consumed.text

    opened = client.post(
        f"/pantry/{product_id}/open", data={"csrf_token": token}, follow_redirects=True
    )
    assert "out of stock, nothing to open" in opened.text
    assert "Opened" not in client.get("/pantry").text


# --------------------------------------------------------------------------- #
# Ownership scoping
# --------------------------------------------------------------------------- #


def test_another_household_gets_404(client, fresh_client):
    register_household(client)
    create_product(client, "Private Reserve", quantity_on_hand=3)
    product_id = _product_id(client, "Private Reserve")
    create_chore(client, "Private Chore")
    chore_html = client.get("/chores").text
    chore_id = re.search(r'href="/chores/(\d+)/edit">\s*Private Chore', chore_html).group(1)

    register_household(fresh_client)
    assert fresh_client.get(f"/pantry/{product_id}/edit").status_code == 404
    token = form_token(fresh_client, "/pantry")
    assert (
        fresh_client.post(
            f"/pantry/{product_id}/consume", data={"csrf_token": token, "amount": "1"}
        ).status_code
        == 404
    )
    assert (
        fresh_client.post(
            f"/pantry/{product_id}/delete", data={"csrf_token": token}
        ).status_code
        == 404
    )
    assert (
        fresh_client.post(
            f"/chores/{chore_id}/complete", data={"csrf_token": token}
        ).status_code
        == 404
    )
    # The owner's rows survived the attempts.
    assert "Private Reserve" in client.get("/pantry").text


# --------------------------------------------------------------------------- #
# Shopping list
# --------------------------------------------------------------------------- #


def test_shopping_list_suggests_refill_to_minimum(client):
    register_household(client)
    create_product(client, "Chopped Tomatoes", unit="tin", quantity_on_hand=2, minimum_stock=5)
    create_product(client, "Basmati Rice", unit="g", quantity_on_hand=4, minimum_stock=1)

    page = client.get("/shopping-list")
    assert page.status_code == 200
    rows = table_body(page.text)
    assert "Chopped Tomatoes" in rows
    assert "Basmati Rice" not in rows
    assert "3 tin" in rows


def test_shopping_list_empty_state(client):
    register_household(client)
    create_product(client, "Basmati Rice", unit="g", quantity_on_hand=4, minimum_stock=1)
    page = client.get("/shopping-list")
    assert "Nothing to buy" in page.text
    assert 'href="/pantry"' in page.text


def test_shopping_list_reuses_expiry_badge(client):
    register_household(client)
    soon = (dt.date.today() + dt.timedelta(days=2)).isoformat()
    create_product(
        client,
        "Baby Spinach",
        unit="bag",
        quantity_on_hand=0,
        minimum_stock=1,
        best_before_date=soon,
    )
    page = client.get("/shopping-list")
    assert "Expiring" in page.text
    assert "1 bag" in page.text


# --------------------------------------------------------------------------- #
# Chores
# --------------------------------------------------------------------------- #


def _chore_id(client, title: str) -> str:
    html = client.get("/chores").text
    match = re.search(r'href="/chores/(\d+)/edit">\s*' + re.escape(title), html)
    assert match is not None, f"{title} is not on the chores page"
    return match.group(1)


def test_chore_create_sets_next_due_date(client):
    register_household(client)
    response = create_chore(client, "Water plants", frequency_days=3)
    assert response.status_code == 303

    page = client.get("/chores")
    assert "Water plants" in page.text
    assert "Never" in page.text
    assert "Upcoming" in page.text

    with Session(engine) as session:
        chore = session.scalars(select(Chore).where(Chore.title == "Water plants")).one()
        assert chore.next_due_date == dt.date.today() + dt.timedelta(days=3)
        assert chore.last_completed_at is None


def test_completing_a_chore_advances_from_today(client):
    register_household(client)
    create_chore(client, "Clean the bathroom", frequency_days=7)
    chore_id = _chore_id(client, "Clean the bathroom")

    # Backdate it so the chore is overdue when completed.
    with Session(engine) as session:
        chore = session.scalars(select(Chore).where(Chore.id == int(chore_id))).one()
        chore.next_due_date = dt.date.today() - dt.timedelta(days=5)
        session.add(chore)
        session.commit()

    assert "Overdue" in client.get("/chores").text

    token = form_token(client, "/chores")
    response = client.post(
        f"/chores/{chore_id}/complete", data={"csrf_token": token}, follow_redirects=True
    )
    assert response.status_code == 200
    assert "Yesterday at" in response.text or "Today at" in response.text
    assert "Upcoming" in response.text

    with Session(engine) as session:
        chore = session.scalars(select(Chore).where(Chore.id == int(chore_id))).one()
        assert chore.next_due_date == dt.date.today() + dt.timedelta(days=7)
        assert chore.last_completed_at is not None


def test_chore_validation_rejects_blank_title_and_zero_frequency(client):
    register_household(client)
    page = client.get("/chores/new")
    response = client.post(
        "/chores",
        data={"csrf_token": csrf_from(page), "title": "", "frequency_days": "0"},
        follow_redirects=False,
    )
    assert response.status_code == 400
    assert "This field is required." in response.text
    assert "frequency must be 1 or more" in response.text
    page = client.get("/chores")
    assert "No chores yet" in page.text
    assert table_body(page.text) == ""


def test_chore_list_is_ordered_and_labelled(client):
    register_household(client)
    create_chore(client, "Later chore", frequency_days=9)
    create_chore(client, "Sooner chore", frequency_days=2)
    later_id = _chore_id(client, "Later chore")

    with Session(engine) as session:
        later = session.scalars(select(Chore).where(Chore.id == int(later_id))).one()
        later.next_due_date = dt.date.today() + dt.timedelta(days=20)
        session.add(later)
        session.commit()

    rows = table_body(client.get("/chores").text)
    assert rows.index("Sooner chore") < rows.index("Later chore")
    assert "Upcoming" in rows

    token = form_token(client, "/chores")
    delete = client.post(f"/chores/{later_id}/delete", data={"csrf_token": token}, follow_redirects=False)
    assert delete.status_code == 303
    remaining = table_body(client.get("/chores").text)
    assert "Later chore" not in remaining
    assert "Sooner chore" in remaining


# --------------------------------------------------------------------------- #
# Dashboard
# --------------------------------------------------------------------------- #


def test_dashboard_counts_and_lists_for_a_controlled_household(client):
    register_household(client)
    today = dt.date.today()
    create_product(
        client,
        "Expired Yoghurt",
        quantity_on_hand=1,
        minimum_stock=2,
        best_before_date=(today - dt.timedelta(days=3)).isoformat(),
    )
    create_product(
        client,
        "Expired Bread",
        quantity_on_hand=1,
        minimum_stock=0,
        best_before_date=(today - dt.timedelta(days=1)).isoformat(),
    )
    create_product(
        client,
        "Expiring Milk",
        quantity_on_hand=1,
        minimum_stock=0,
        best_before_date=(today + dt.timedelta(days=3)).isoformat(),
    )
    create_product(client, "Undated Rice", quantity_on_hand=1, minimum_stock=0)

    create_chore(client, "Overdue chore", frequency_days=7)
    create_chore(client, "Due chore", frequency_days=7)
    create_chore(client, "Upcoming chore", frequency_days=7)

    with Session(engine) as session:
        overdue = session.scalars(select(Chore).where(Chore.title == "Overdue chore")).one()
        overdue.next_due_date = today - dt.timedelta(days=2)
        due = session.scalars(select(Chore).where(Chore.title == "Due chore")).one()
        due.next_due_date = today
        session.add(overdue)
        session.add(due)
        session.commit()

    page = client.get("/dashboard")
    assert page.status_code == 200
    assert tile_value(page.text, "Products") == 4
    assert tile_value(page.text, "Expired") == 2
    assert tile_value(page.text, "Expiring") == 1
    assert tile_value(page.text, "Below minimum") == 1
    assert tile_value(page.text, "Chores due") == 2

    # Nearest expiry first, and the undated product never appears in the panel.
    expiring_panel = page.text.split("Next to expire", 1)[1]
    assert expiring_panel.index("Expired Yoghurt") < expiring_panel.index("Expired Bread")
    assert expiring_panel.index("Expired Bread") < expiring_panel.index("Expiring Milk")
    assert "Undated Rice" not in expiring_panel.split("Chores next up", 1)[0]

    chores_panel = page.text.split("Chores next up", 1)[1]
    assert chores_panel.index("Overdue chore") < chores_panel.index("Upcoming chore")


def test_dashboard_empty_state_invites_first_records(client):
    register_household(client)
    page = client.get("/dashboard")
    assert "Your pantry is empty" in page.text
    assert tile_value(page.text, "Products") == 0
    assert 'href="/pantry/new"' in page.text
    assert 'href="/chores/new"' in page.text


# --------------------------------------------------------------------------- #
# Static assets and seed data
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    "asset,content_type",
    [
        ("/static/style.css", "text/css"),
        ("/static/fonts.css", "text/css"),
        ("/static/app.js", "javascript"),
        ("/static/favicon.svg", "image/svg+xml"),
    ],
)
def test_static_assets_are_served_locally(client, asset, content_type):
    response = client.get(asset)
    assert response.status_code == 200
    assert content_type in response.headers["content-type"]


def test_security_headers_are_present(client):
    response = client.get("/login")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "default-src 'self'" in response.headers["content-security-policy"]
    assert response.headers["referrer-policy"] == "strict-origin-when-cross-origin"


def test_demo_household_pages_all_render(client):
    sign_in(client)
    for path in ("/dashboard", "/pantry", "/pantry/new", "/shopping-list", "/chores", "/chores/new"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert len(response.text) > 800, path


def test_seeded_shopping_list_is_populated(client):
    sign_in(client)
    page = client.get("/shopping-list")
    assert "Nothing to buy" not in page.text
    assert "Chopped Tomatoes" in page.text


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_unknown_page_renders_the_app_shell_404(client):
    sign_in(client)
    response = client.get("/pantry/999999/edit")
    assert response.status_code == 404
    assert "Nothing here" in response.text
    assert "Pantrykeep" in response.text


def test_repeated_failed_logins_are_throttled(client):
    from pantrykeep.ratelimit import reset

    reset()
    email = unique_email("throttle")
    for _ in range(10):
        sign_in(client, email=email, password="wrong-password-1")

    response = sign_in(client, email=email, password="wrong-password-1")
    assert response.status_code == 400
    assert "Too many sign-in attempts" in response.text
    reset()
