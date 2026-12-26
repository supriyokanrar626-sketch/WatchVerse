"""Orders API (simulated payments, no real gateway)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlmodel import Session

from .. import services
from ..database import get_session
from ..deps import get_session_id
from ..models import OrderIn

router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("")
def place_order(payload: OrderIn, session: Session = Depends(get_session),
                sid: str = Depends(get_session_id)) -> Any:
    ok, message, order, cart = services.create_order(session, sid, payload.model_dump())
    if not ok:
        return JSONResponse(status_code=400, content={"ok": False, "message": message, "cart": cart})
    return {"ok": True, "message": message, "order": order, "cart": cart}


@router.get("")
def list_orders(session: Session = Depends(get_session), sid: str = Depends(get_session_id)) -> dict[str, Any]:
    orders = services.list_orders(session, sid)
    return {"ok": True, "orders": orders, "count": len(orders)}


@router.get("/{order_number}")
def get_order(order_number: str, session: Session = Depends(get_session),
              sid: str = Depends(get_session_id)) -> Any:
    order = services.get_order(session, sid, order_number.strip().upper())
    if order is None:
        return JSONResponse(status_code=404, content={"ok": False, "message": f"I couldn't find order {order_number} for this session."})
    return {"ok": True, "order": order}
