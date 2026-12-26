"""AI concierge chat + AI status endpoints."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from sqlmodel import Session

from .. import ai_engine, services
from ..ai_llm import ollama
from ..config import settings
from ..database import get_session
from ..deps import get_session_id
from ..models import ChatIn

router = APIRouter(prefix="/api", tags=["chat"])


@router.post("/chat")
def chat(payload: ChatIn, session: Session = Depends(get_session),
         sid: str = Depends(get_session_id)) -> dict[str, Any]:
    result = ai_engine.handle_chat(
        session, sid, payload.message, page=payload.page, product_slug=payload.product_slug,
    )
    # Always include fresh cart/wishlist snapshots.
    result["cart"] = services.cart_state(session, sid)
    result["wishlist"] = services.wishlist_state(session, sid)
    return result


@router.get("/chat/history")
def chat_history(session: Session = Depends(get_session), sid: str = Depends(get_session_id)) -> dict[str, Any]:
    hist = ai_engine.get_history(session, sid)
    return {
        "messages": hist.get("messages", []),
        "flow_active": hist.get("flow_active", False),
        "cart": services.cart_state(session, sid),
        "wishlist": services.wishlist_state(session, sid),
    }


@router.post("/chat/reset")
def chat_reset(session: Session = Depends(get_session), sid: str = Depends(get_session_id)) -> dict[str, Any]:
    out = ai_engine.reset_chat(session, sid)
    out["cart"] = services.cart_state(session, sid)
    out["wishlist"] = services.wishlist_state(session, sid)
    return out


@router.get("/ai/status")
def ai_status() -> dict[str, Any]:
    st = ollama.status()
    return {
        "ok": True,
        **st,
        "coupons": sorted(settings.coupons),
        "ai_enabled": settings.ai_enabled,
    }
