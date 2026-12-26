"""Shared FastAPI dependencies."""
from __future__ import annotations

import uuid

from fastapi import Request


def get_session_id(request: Request) -> str:
    """Per-browser guest session id resolved by SessionMiddleware."""
    sid = getattr(request.state, "session_id", None)
    if not sid:
        sid = uuid.uuid4().hex
        request.state.session_id = sid
    return sid
