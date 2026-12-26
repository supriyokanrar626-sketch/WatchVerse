"""Wishlist API."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Body, Depends
from fastapi.responses import JSONResponse
from sqlmodel import Session

from .. import services
from ..database import get_session
from ..deps import get_session_id
from ..models import WishlistMoveIn, WishlistToggleIn

router = APIRouter(prefix="/api/wishlist", tags=["wishlist"])


@router.get("")
def get_wishlist(session: Session = Depends(get_session), sid: str = Depends(get_session_id)) -> dict[str, Any]:
    return {"ok": True, "wishlist": services.wishlist_state(session, sid)}


@router.post("/toggle")
def toggle(payload: WishlistToggleIn, session: Session = Depends(get_session),
           sid: str = Depends(get_session_id)) -> Any:
    ok, message, saved, wishlist = services.toggle_wishlist(session, sid, payload.slug)
    if not ok:
        return JSONResponse(status_code=404, content={"ok": False, "message": message, "saved": False, "wishlist": wishlist})
    return {"ok": True, "message": message, "saved": saved, "wishlist": wishlist}


@router.delete("/items/{slug}")
def delete_item(slug: str, session: Session = Depends(get_session),
                sid: str = Depends(get_session_id)) -> Any:
    ok, message, wishlist = services.remove_wishlist(session, sid, slug)
    if not ok:
        return JSONResponse(status_code=404, content={"ok": False, "message": message, "wishlist": wishlist})
    return {"ok": True, "message": message, "wishlist": wishlist}


@router.post("/move")
def move_to_cart(payload: WishlistMoveIn | None = Body(default=None),
                 session: Session = Depends(get_session), sid: str = Depends(get_session_id)) -> Any:
    ok, message, cart, wishlist = services.move_wishlist_to_cart(session, sid, payload.slug if payload else None)
    if not ok:
        return JSONResponse(status_code=400, content={"ok": False, "message": message, "cart": cart, "wishlist": wishlist})
    return {"ok": True, "message": message, "cart": cart, "wishlist": wishlist}
