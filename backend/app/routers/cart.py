"""Shopping bag (cart) API."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlmodel import Session

from .. import services
from ..database import get_session
from ..deps import get_session_id
from ..models import CartAddIn, CartUpdateIn, CouponIn

router = APIRouter(prefix="/api/cart", tags=["cart"])


@router.get("")
def get_cart(session: Session = Depends(get_session), sid: str = Depends(get_session_id)) -> dict[str, Any]:
    return {"ok": True, "cart": services.cart_state(session, sid)}


@router.post("/items")
def add_item(payload: CartAddIn, session: Session = Depends(get_session),
             sid: str = Depends(get_session_id)) -> dict[str, Any]:
    ok, message, cart = services.add_to_cart(session, sid, payload.slug, payload.quantity)
    if not ok:
        p = services.get_product(session, payload.slug)
        status = 404 if p is None else 400
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=status, content={"ok": False, "message": message, "cart": cart})
    return {"ok": True, "message": message, "cart": cart}


@router.patch("/items/{slug}")
def update_item(slug: str, payload: CartUpdateIn, session: Session = Depends(get_session),
                sid: str = Depends(get_session_id)) -> dict[str, Any]:
    ok, message, cart = services.update_cart_item(session, sid, slug, payload.quantity)
    if not ok:
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=404, content={"ok": False, "message": message, "cart": cart})
    return {"ok": True, "message": message, "cart": cart}


@router.delete("/items/{slug}")
def delete_item(slug: str, session: Session = Depends(get_session),
                sid: str = Depends(get_session_id)) -> dict[str, Any]:
    ok, message, cart = services.remove_from_cart(session, sid, slug)
    if not ok:
        from fastapi.responses import JSONResponse
        return JSONResponse(status_code=404, content={"ok": False, "message": message, "cart": cart})
    return {"ok": True, "message": message, "cart": cart}


@router.delete("")
def clear(session: Session = Depends(get_session), sid: str = Depends(get_session_id)) -> dict[str, Any]:
    cart = services.clear_cart(session, sid)
    return {"ok": True, "message": "Your bag is now empty.", "cart": cart}


@router.post("/coupon")
def apply_coupon(payload: CouponIn, session: Session = Depends(get_session),
                 sid: str = Depends(get_session_id)) -> dict[str, Any]:
    # Always 200 with ok flag — the UI shows the message either way.
    ok, message, cart = services.apply_coupon(session, sid, payload.code)
    return {"ok": ok, "message": message, "cart": cart}


@router.delete("/coupon")
def remove_coupon(session: Session = Depends(get_session), sid: str = Depends(get_session_id)) -> dict[str, Any]:
    cart = services.remove_coupon(session, sid)
    return {"ok": True, "message": "Coupon removed.", "cart": cart}
