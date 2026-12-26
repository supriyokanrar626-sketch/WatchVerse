"""WatchVerse FastAPI application entry point."""
from __future__ import annotations

import re
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exception_handlers import http_exception_handler, request_validation_exception_handler
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlmodel import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import catalog, services
from .config import APP_DIR, settings
from .database import create_db_and_tables, engine
from .routers import cart, chat, orders, products, wishlist

BASE_DIR = Path(__file__).resolve().parent
TEMPLATES_DIR = BASE_DIR / "templates"
STATIC_DIR = BASE_DIR / "static"
SESSION_RE = re.compile(r"^[A-Za-z0-9_-]{8,64}$")
SESSION_COOKIE = "wv_session"

templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


def _new_session_id() -> str:
    return uuid.uuid4().hex


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    with Session(engine) as session:
        services.seed_database(session)
    yield


app = FastAPI(title="WatchVerse", version="1.0.0", lifespan=lifespan)


# ---------------------------------------------------------------------------
# Guest session middleware (X-Session-Id header from localStorage, else cookie)
# ---------------------------------------------------------------------------
@app.middleware("http")
async def session_middleware(request: Request, call_next):
    path = request.url.path
    if path.startswith("/static"):
        return await call_next(request)

    header_sid = (request.headers.get("x-session-id") or "").strip()
    cookie_sid = (request.cookies.get(SESSION_COOKIE) or "").strip()
    sid = ""
    if SESSION_RE.match(header_sid):
        sid = header_sid
    elif SESSION_RE.match(cookie_sid):
        sid = cookie_sid
    is_new = not sid
    if is_new:
        sid = _new_session_id()
    request.state.session_id = sid
    response = await call_next(request)
    response.headers["X-Session-Id"] = sid
    if is_new or cookie_sid != sid:
        response.set_cookie(
            key=SESSION_COOKIE, value=sid, max_age=60 * 60 * 24 * 365,
            path="/", samesite="lax", httponly=False,
        )
    return response


# ---------------------------------------------------------------------------
# Error handlers
# ---------------------------------------------------------------------------
@app.exception_handler(StarletteHTTPException)
async def http_exc_handler(request: Request, exc: StarletteHTTPException):
    if exc.status_code == 404:
        if request.url.path.startswith("/api/"):
            return JSONResponse(status_code=404, content={"ok": False, "message": exc.detail or "Not found"})
        return templates.TemplateResponse(
            request=request, name="404.html", context={"boot": {"page": "404"}}, status_code=404,
        )
    return await http_exception_handler(request, exc)


@app.exception_handler(RequestValidationError)
async def validation_exc_handler(request: Request, exc: RequestValidationError):
    if request.url.path.startswith("/api/"):
        return JSONResponse(
            status_code=422,
            content={"ok": False, "message": "Please check the values you sent and try again.", "detail": str(exc.errors()[:3])},
        )
    return await request_validation_exception_handler(request, exc)


# ---------------------------------------------------------------------------
# Routers + static
# ---------------------------------------------------------------------------
app.include_router(products.router)
app.include_router(cart.router)
app.include_router(wishlist.router)
app.include_router(orders.router)
app.include_router(chat.router)

app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.get("/healthz")
def healthz() -> dict[str, Any]:
    return {"ok": True, "app": settings.app_name, "status": "healthy"}


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def _render(request: Request, name: str, boot: dict[str, Any], status_code: int = 200, **extra: Any):
    context = {"request": request, "boot": boot, **extra}
    return templates.TemplateResponse(request=request, name=name, context=context, status_code=status_code)


@app.get("/", response_class=HTMLResponse)
def home_page(request: Request):
    return _render(request, "home.html", {"page": "home"})


@app.get("/watches", response_class=HTMLResponse)
def watches_page(request: Request):
    return _render(request, "collection.html", {"page": "watches"})


@app.get("/watches/{slug}", response_class=HTMLResponse)
def product_page(request: Request, slug: str):
    with Session(engine) as session:
        p = services.get_product(session, slug)
        if p is None:
            return _render(request, "404.html", {"page": "404", "query": slug}, status_code=404)
        if p.slug != slug:
            return RedirectResponse(url=f"/watches/{p.slug}", status_code=307)
        product = catalog.serialize_product(p)
    return _render(request, "product.html", {"page": "product", "slug": p.slug, "product": product}, product=product)


@app.get("/checkout", response_class=HTMLResponse)
def checkout_page(request: Request, view: str = "cart"):
    view = "checkout" if view == "checkout" else "cart"
    return _render(request, "checkout.html", {"page": "checkout", "view": view})


@app.get("/wishlist", response_class=HTMLResponse)
def wishlist_page(request: Request):
    return _render(request, "wishlist.html", {"page": "wishlist"})
