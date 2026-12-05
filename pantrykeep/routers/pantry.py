"""Pantry stock: list, create, edit, delete, consume and open."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import RedirectResponse
from sqlmodel import Session

from .. import rules
from ..csrf import csrf_protect
from ..db import get_session
from ..deps import get_owned_product, require_user
from ..forms import parse_optional_date, parse_required_text, parse_whole_number
from ..models import Product, User
from ..queries import pantry_products
from ..web import flash, render

router = APIRouter(dependencies=[Depends(require_user)])

UNIT_SUGGESTIONS = ["pcs", "g", "kg", "ml", "L", "bag", "tin", "bottle", "pack"]


def _empty_form() -> dict[str, str]:
    return {
        "name": "",
        "category": "",
        "unit": "",
        "quantity_on_hand": "",
        "minimum_stock": "",
        "best_before_date": "",
    }


def _form_from(product: Product) -> dict[str, str]:
    return {
        "name": product.name,
        "category": product.category,
        "unit": product.unit,
        "quantity_on_hand": str(product.quantity_on_hand),
        "minimum_stock": str(product.minimum_stock),
        "best_before_date": product.best_before_date.isoformat()
        if product.best_before_date
        else "",
    }


def _validate(form: dict[str, str]) -> tuple[dict, dict[str, str]]:
    errors: dict[str, str] = {}
    cleaned = {
        "name": parse_required_text(form.get("name", ""), "name", errors, max_length=120),
        "category": parse_required_text(
            form.get("category", ""), "category", errors, max_length=80
        ),
        "unit": parse_required_text(form.get("unit", ""), "unit", errors, max_length=24),
        "quantity_on_hand": parse_whole_number(
            form.get("quantity_on_hand", ""),
            "quantity_on_hand",
            errors,
            minimum=0,
            label="quantity on hand",
        ),
        "minimum_stock": parse_whole_number(
            form.get("minimum_stock", ""),
            "minimum_stock",
            errors,
            minimum=0,
            label="minimum stock",
        ),
        "best_before_date": parse_optional_date(
            form.get("best_before_date", ""), "best_before_date", errors
        ),
    }
    return cleaned, errors


@router.get("/pantry")
def pantry_list(
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    products = pantry_products(session, user.id)
    return render(
        request,
        "pantry/list.html",
        {
            "products": products,
            "below_minimum_count": len(
                [p for p in products if rules.requires_restock(p.quantity_on_hand, p.minimum_stock)]
            ),
        },
    )


@router.get("/pantry/new")
def pantry_new(request: Request, user: User = Depends(require_user)):
    return render(
        request,
        "pantry/form.html",
        {
            "product": None,
            "form": _empty_form(),
            "errors": {},
            "unit_suggestions": UNIT_SUGGESTIONS,
        },
    )


@router.post("/pantry", dependencies=[Depends(csrf_protect)])
def pantry_create(
    request: Request,
    name: str = Form(""),
    category: str = Form(""),
    unit: str = Form(""),
    quantity_on_hand: str = Form(""),
    minimum_stock: str = Form(""),
    best_before_date: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    form = {
        "name": name,
        "category": category,
        "unit": unit,
        "quantity_on_hand": quantity_on_hand,
        "minimum_stock": minimum_stock,
        "best_before_date": best_before_date,
    }
    cleaned, errors = _validate(form)
    if errors:
        return render(
            request,
            "pantry/form.html",
            {
                "product": None,
                "form": form,
                "errors": errors,
                "unit_suggestions": UNIT_SUGGESTIONS,
            },
            status_code=400,
        )

    product = Product(user_id=user.id, **cleaned)
    session.add(product)
    session.commit()
    flash(request, "success", f"{product.name} added to the pantry.")
    return RedirectResponse("/pantry", status_code=303)


@router.get("/pantry/{product_id}/edit")
def pantry_edit(
    product_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    product = get_owned_product(product_id, user, session)
    return render(
        request,
        "pantry/form.html",
        {
            "product": product,
            "form": _form_from(product),
            "errors": {},
            "unit_suggestions": UNIT_SUGGESTIONS,
        },
    )


@router.post("/pantry/{product_id}/edit", dependencies=[Depends(csrf_protect)])
def pantry_update(
    product_id: int,
    request: Request,
    name: str = Form(""),
    category: str = Form(""),
    unit: str = Form(""),
    quantity_on_hand: str = Form(""),
    minimum_stock: str = Form(""),
    best_before_date: str = Form(""),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    product = get_owned_product(product_id, user, session)
    form = {
        "name": name,
        "category": category,
        "unit": unit,
        "quantity_on_hand": quantity_on_hand,
        "minimum_stock": minimum_stock,
        "best_before_date": best_before_date,
    }
    cleaned, errors = _validate(form)
    if errors:
        return render(
            request,
            "pantry/form.html",
            {
                "product": product,
                "form": form,
                "errors": errors,
                "unit_suggestions": UNIT_SUGGESTIONS,
            },
            status_code=400,
        )

    for field, value in cleaned.items():
        setattr(product, field, value)
    session.add(product)
    session.commit()
    flash(request, "success", f"{product.name} updated.")
    return RedirectResponse("/pantry", status_code=303)


@router.post("/pantry/{product_id}/consume", dependencies=[Depends(csrf_protect)])
def pantry_consume(
    product_id: int,
    request: Request,
    amount: str = Form("1"),
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    product = get_owned_product(product_id, user, session)

    try:
        parsed_amount = int((amount or "").strip())
    except ValueError:
        flash(request, "error", "Enter a whole number of units to consume.")
        return RedirectResponse("/pantry", status_code=303)

    if parsed_amount < 1:
        flash(request, "error", "Consume at least 1 unit.")
        return RedirectResponse("/pantry", status_code=303)

    if product.quantity_on_hand == 0:
        flash(
            request,
            "error",
            f"{product.name} is already out of stock — add it to the shopping list.",
        )
        return RedirectResponse("/pantry", status_code=303)

    if parsed_amount > product.quantity_on_hand:
        flash(
            request,
            "error",
            f"Only {product.quantity_on_hand} {product.unit} of {product.name} left — "
            f"cannot consume {parsed_amount}.",
        )
        return RedirectResponse("/pantry", status_code=303)

    product.quantity_on_hand -= parsed_amount
    session.add(product)
    session.commit()
    flash(
        request,
        "success",
        f"Consumed {parsed_amount} {product.unit} of {product.name}. "
        f"{product.quantity_on_hand} left.",
    )
    return RedirectResponse("/pantry", status_code=303)


@router.post("/pantry/{product_id}/open", dependencies=[Depends(csrf_protect)])
def pantry_open(
    product_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    product = get_owned_product(product_id, user, session)
    if product.quantity_on_hand == 0:
        flash(request, "error", f"{product.name} is out of stock, nothing to open.")
        return RedirectResponse("/pantry", status_code=303)

    product.opened = True
    session.add(product)
    session.commit()
    flash(request, "success", f"{product.name} marked as opened.")
    return RedirectResponse("/pantry", status_code=303)


@router.post("/pantry/{product_id}/delete", dependencies=[Depends(csrf_protect)])
def pantry_delete(
    product_id: int,
    request: Request,
    user: User = Depends(require_user),
    session: Session = Depends(get_session),
):
    product = get_owned_product(product_id, user, session)
    name = product.name
    session.delete(product)
    session.commit()
    flash(request, "success", f"{name} removed from the pantry.")
    return RedirectResponse("/pantry", status_code=303)
