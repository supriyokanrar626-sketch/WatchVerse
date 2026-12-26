"""Product catalog, search, metadata and reviews API."""
from __future__ import annotations

import re
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlmodel import Session

from .. import catalog, services
from ..config import settings
from ..database import get_session
from ..models import Product, ReviewIn

router = APIRouter(prefix="/api", tags=["products"])

PRICE_BUCKETS: list[dict[str, Any]] = [
    {"key": "0-25000", "label": "Under ₹25,000", "min": 0, "max": 25000},
    {"key": "25000-50000", "label": "₹25,000 – ₹50,000", "min": 25000, "max": 50000},
    {"key": "50000-150000", "label": "₹50,000 – ₹1,50,000", "min": 50000, "max": 150000},
    {"key": "150000-999999", "label": "Above ₹1,50,000", "min": 150000, "max": 999999},
]
SORT_KEYS = {"featured", "popularity", "rating", "price-asc", "price-desc", "discount", "newest"}


def _csv(value: str | None) -> list[str]:
    if not value:
        return []
    return [part.strip() for part in str(value).split(",") if part.strip()]


def gender_matches(product: Product, wanted: list[str]) -> bool:
    """Inclusive rule: Men / Women also include Unisex watches; Unisex alone is exact."""
    wl = {w.strip().lower() for w in wanted if w and w.strip()}
    if not wl:
        return True
    pg = (product.gender or "").lower()
    if pg == "unisex":
        return bool(wl & {"men", "women", "unisex"})
    return pg in wl


def filter_products(
    products: list[Product],
    *,
    q: str | None = None,
    brands: list[str] | None = None,
    categories: list[str] | None = None,
    genders: list[str] | None = None,
    occasions: list[str] | None = None,
    tags: list[str] | None = None,
    price_ranges: list[str] | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    featured: bool | None = None,
) -> list[Product]:
    """AND across facets, OR within a facet."""
    pool = list(products)
    if featured is not None:
        pool = [p for p in pool if bool(p.is_featured) == featured]
    if brands:
        wanted = {b.lower() for b in brands}
        pool = [p for p in pool if (p.brand or "").lower() in wanted]
    if categories:
        wanted = {c.lower() for c in categories}
        pool = [p for p in pool if (p.category or "").lower() in wanted]
    if genders:
        pool = [p for p in pool if gender_matches(p, genders)]
    if occasions:
        wanted = {o.lower() for o in occasions}
        pool = [p for p in pool if wanted & {o.lower() for o in (p.occasion or [])}]
    if tags:
        wanted = {t.lower() for t in tags}
        pool = [p for p in pool if wanted & {t.lower() for t in (p.tags or [])}]
    if price_ranges:
        bounds: list[tuple[int, int]] = []
        for r in price_ranges:
            m = re.match(r"^(\d+)\s*-\s*(\d+)$", str(r).replace(",", "").strip())
            if m:
                bounds.append((int(m.group(1)), int(m.group(2))))
        if bounds:
            pool = [p for p in pool if any(lo <= p.price <= hi for lo, hi in bounds)]
    if min_price is not None:
        pool = [p for p in pool if p.price >= min_price]
    if max_price is not None:
        pool = [p for p in pool if p.price <= max_price]
    if q and q.strip():
        pool = catalog.search_products(pool, q)
    return pool


def sort_products(items: list[Product], sort: str | None) -> list[Product]:
    s = (sort or "featured").lower()
    if s == "popularity":
        return sorted(items, key=lambda p: (-p.reviews_count, p.featured_rank, p.id or 0))
    if s == "rating":
        return sorted(items, key=lambda p: (-p.rating, -p.reviews_count, p.featured_rank))
    if s == "price-asc":
        return sorted(items, key=lambda p: (p.price, p.featured_rank, p.id or 0))
    if s == "price-desc":
        return sorted(items, key=lambda p: (-p.price, p.featured_rank, p.id or 0))
    if s == "discount":
        return sorted(items, key=lambda p: (-p.discount_pct, -p.rating, p.featured_rank))
    if s == "newest":
        badge_rank = {"NEW": 0, "TRENDING": 1, "LIMITED": 2, "HERITAGE": 3}
        return sorted(items, key=lambda p: (badge_rank.get((p.badge or "").upper(), 4), -(p.id or 0)))
    return sorted(items, key=lambda p: (p.featured_rank, -p.rating, p.id or 0))


def compute_facets(products: list[Product]) -> dict[str, Any]:
    def count(pred) -> int:
        return sum(1 for p in products if pred(p))

    brands = [{"name": b, "count": count(lambda p, b=b: p.brand == b)} for b in catalog.BRANDS]
    known = set(catalog.BRANDS)
    for extra in sorted({p.brand for p in products} - known):
        brands.append({"name": extra, "count": count(lambda p, b=extra: p.brand == b)})
    brands = [b for b in brands if b["count"] > 0]

    categories = [{"name": c, "count": count(lambda p, c=c: p.category == c)} for c in catalog.CATEGORIES]
    categories = [c for c in categories if c["count"] > 0]

    genders = [{"name": g, "count": count(lambda p, g=g: p.gender == g)} for g in catalog.GENDERS]

    occasions = [{"name": o, "count": count(lambda p, o=o: o in (p.occasion or []))} for o in catalog.OCCASIONS]

    tags = [{"name": t, "count": count(lambda p, t=t: t in (p.tags or []))} for t in catalog.TAG_FILTERS]
    tags = [t for t in tags if t["count"] > 0]

    price_ranges = [
        {**b, "count": count(lambda p, b=b: b["min"] <= p.price <= b["max"])} for b in PRICE_BUCKETS
    ]

    prices = [p.price for p in products] or [0]
    return {
        "brands": brands,
        "categories": categories,
        "genders": genders,
        "occasions": occasions,
        "tags": tags,
        "price_ranges": price_ranges,
        "total": len(products),
        "min_price": min(prices),
        "max_price": max(prices),
    }


def _require_product(session: Session, slug: str) -> Product:
    p = services.get_product(session, slug)
    if p is None:
        raise HTTPException(status_code=404, detail="Watch not found")
    return p


@router.get("/products")
def list_products(
    q: str | None = Query(default=None, max_length=120),
    brands: str | None = Query(default=None, description="Comma separated brand names"),
    brand: str | None = Query(default=None, description="Single brand shortcut"),
    category: str | None = Query(default=None),
    gender: str | None = Query(default=None, description="Comma separated: Men,Women,Unisex"),
    occasions: str | None = Query(default=None, description="Comma separated occasions"),
    occasion: str | None = Query(default=None, description="Single occasion shortcut"),
    tags: str | None = Query(default=None, description="Comma separated tags"),
    tag: str | None = Query(default=None, description="Single tag shortcut"),
    price_ranges: str | None = Query(default=None, description="Comma separated ranges like 0-25000"),
    min_price: int | None = Query(default=None, ge=0),
    max_price: int | None = Query(default=None, ge=0),
    price_under: int | None = Query(default=None, ge=0),
    featured: bool | None = Query(default=None),
    sort: str = Query(default="featured"),
    limit: int = Query(default=100, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    session: Session = Depends(get_session),
) -> dict[str, Any]:
    products = services.all_products(session)
    brand_list = _csv(brands) + ([brand] if brand else [])
    occasion_list = _csv(occasions) + ([occasion] if occasion else [])
    tag_list = _csv(tags) + ([tag] if tag else [])
    range_list = _csv(price_ranges)
    upper = min(x for x in (max_price, price_under) if x is not None) if (max_price is not None or price_under is not None) else None
    sort_key = sort.lower() if sort and sort.lower() in SORT_KEYS else "featured"

    matched = filter_products(
        products,
        q=q,
        brands=brand_list,
        categories=[category] if category else [],
        genders=_csv(gender),
        occasions=occasion_list,
        tags=tag_list,
        price_ranges=range_list,
        min_price=min_price,
        max_price=upper,
        featured=featured,
    )
    # With a free-text query + default sort, keep relevance ranking from search.
    if q and q.strip() and sort_key == "featured":
        ordered = matched
    else:
        ordered = sort_products(matched, sort_key)

    total = len(ordered)
    page_items = ordered[offset: offset + limit]
    return {
        "items": [catalog.serialize_product(p) for p in page_items],
        "total": total,
        "limit": limit,
        "offset": offset,
        "sort": sort_key,
        "facets": compute_facets(products),
    }


@router.get("/products/{slug}")
def product_detail(slug: str, session: Session = Depends(get_session)) -> dict[str, Any]:
    p = _require_product(session, slug)
    reviews = services.product_reviews(session, p)
    related = services.related_products(session, p, limit=4)
    breakdown = {
        str(star): sum(1 for r in reviews if int(round(float(r["rating"]))) == star) for star in range(5, 0, -1)
    }
    return {
        "product": catalog.serialize_product(p),
        "reviews": reviews,
        "related": [catalog.serialize_product(x) for x in related],
        "review_breakdown": breakdown,
    }


@router.get("/products/{slug}/related")
def product_related(slug: str, limit: int = Query(default=4, ge=1, le=8),
                    session: Session = Depends(get_session)) -> dict[str, Any]:
    p = _require_product(session, slug)
    related = services.related_products(session, p, limit=limit)
    return {"items": [catalog.serialize_product(x) for x in related], "total": len(related)}


@router.get("/products/{slug}/reviews")
def product_reviews(slug: str, session: Session = Depends(get_session)) -> dict[str, Any]:
    p = _require_product(session, slug)
    reviews = services.product_reviews(session, p)
    return {"items": reviews, "count": len(reviews)}


@router.post("/products/{slug}/reviews")
def create_product_review(slug: str, payload: ReviewIn,
                          session: Session = Depends(get_session)) -> dict[str, Any]:
    p = _require_product(session, slug)
    author = re.sub(r"\s+", " ", payload.author or "").strip()
    text = (payload.text or "").strip()
    if len(author) < 2:
        raise HTTPException(status_code=422, detail="Please enter your name (at least 2 characters).")
    if len(text) < 3:
        raise HTTPException(status_code=422, detail="Please write a short review.")
    title = re.sub(r"\s+", " ", payload.title or "").strip() or "Customer review"
    review = services.add_review(session, p, author, payload.rating, title, text)
    session.refresh(p)
    return {
        "ok": True,
        "message": "Thanks! Your review is now live.",
        "review": review,
        "product": catalog.serialize_product(p),
    }


@router.get("/meta")
def get_meta(session: Session = Depends(get_session)) -> dict[str, Any]:
    products = services.all_products(session)
    facets = compute_facets(products)
    return {
        "brands": [b["name"] for b in facets["brands"]],
        "categories": [c["name"] for c in facets["categories"]],
        "genders": catalog.GENDERS,
        "occasions": catalog.OCCASIONS,
        "tags": catalog.TAG_FILTERS,
        "sorts": sorted(SORT_KEYS),
        "price_ranges": facets["price_ranges"],
        "facets": facets,
        "coupons": sorted(settings.coupons),
        "coupon_percent": settings.coupon_percent,
        "free_shipping_threshold": settings.free_shipping_threshold,
        "shipping_fee": settings.shipping_fee,
        "product_count": len(products),
        "currency": "INR",
    }
