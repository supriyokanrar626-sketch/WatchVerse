"""Domain services shared by API routes, pages and the AI engine."""
from __future__ import annotations

import random
import re
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from . import catalog
from .config import settings
from .models import (
    CartItem,
    Order,
    OrderItem,
    Product,
    Review,
    SessionState,
    WishlistItem,
    utcnow,
)

PAYMENT_METHODS = {
    "Cash on Delivery": ("Cash on Delivery", "Pay on Delivery"),
    "Credit / Debit Card": ("Credit / Debit Card", "Paid (simulated)"),
    "UPI / Mobile Wallet": ("UPI / Mobile Wallet", "Paid (simulated)"),
}

PAYMENT_ALIASES = {
    "cod": "Cash on Delivery",
    "cash": "Cash on Delivery",
    "cash on delivery": "Cash on Delivery",
    "card": "Credit / Debit Card",
    "credit card": "Credit / Debit Card",
    "debit card": "Credit / Debit Card",
    "credit / debit card": "Credit / Debit Card",
    "credit/debit card": "Credit / Debit Card",
    "visa": "Credit / Debit Card",
    "mastercard": "Credit / Debit Card",
    "upi": "UPI / Mobile Wallet",
    "gpay": "UPI / Mobile Wallet",
    "google pay": "UPI / Mobile Wallet",
    "phonepe": "UPI / Mobile Wallet",
    "paytm": "UPI / Mobile Wallet",
    "wallet": "UPI / Mobile Wallet",
    "mobile wallet": "UPI / Mobile Wallet",
    "upi / mobile wallet": "UPI / Mobile Wallet",
}


# ---------------------------------------------------------------------------
# Seeding
# ---------------------------------------------------------------------------
def seed_database(session: Session) -> None:
    existing = session.exec(select(Product)).all()
    have = {p.slug: p for p in existing}
    for row in catalog.product_seed_dicts():
        if row["slug"] in have:
            continue
        p = Product(**row)
        session.add(p)
        session.commit()
        session.refresh(p)
        have[p.slug] = p
        _seed_reviews(session, p)
    # Ensure every product has at least 2 reviews (covers pre-existing DBs).
    if not existing:
        return
    for slug, p in have.items():
        count = len(session.exec(select(Review).where(Review.product_id == p.id)).all())
        if count == 0:
            _seed_reviews(session, p)


def _seed_reviews(session: Session, p: Product) -> None:
    for r in catalog.seed_reviews_for(p):
        session.add(Review(
            product_id=p.id,
            author=r["author"],
            rating=r["rating"],
            title=r["title"],
            text=r["text"],
            verified=True,
            created_at=utcnow() - timedelta(days=r["days_ago"]),
        ))
    session.commit()


# ---------------------------------------------------------------------------
# Product helpers
# ---------------------------------------------------------------------------
def all_products(session: Session) -> list[Product]:
    return list(session.exec(select(Product).order_by(Product.featured_rank, Product.id)).all())


def get_product(session: Session, slug: str) -> Product | None:
    slug = (slug or "").strip().lower()
    p = session.exec(select(Product).where(Product.slug == slug)).first()
    if p is None:
        # Allow lookup by SKU or exact name (case-insensitive).
        for cand in all_products(session):
            if cand.sku.lower() == slug or cand.name.lower() == slug:
                return cand
    return p


def product_reviews(session: Session, product: Product) -> list[dict[str, Any]]:
    rows = session.exec(
        select(Review).where(Review.product_id == product.id).order_by(Review.created_at.desc())
    ).all()
    out = []
    for r in rows:
        created = r.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        out.append({
            "id": r.id,
            "author": r.author,
            "rating": r.rating,
            "title": r.title,
            "text": r.text,
            "verified": r.verified,
            "created_at": created.isoformat(),
            "date_label": created.strftime("%b %d, %Y"),
        })
    return out


def related_products(session: Session, p: Product, limit: int = 4) -> list[Product]:
    prods = [x for x in all_products(session) if x.id != p.id]
    ptags = set(p.tags or [])

    def score(x: Product) -> tuple:
        s = 0
        if x.brand == p.brand:
            s += 3
        if x.category == p.category:
            s += 2
        s += len(ptags & set(x.tags or []))
        if abs(x.price - p.price) <= max(5000, p.price * 0.35):
            s += 1
        return (-s, x.featured_rank, x.id or 0)

    prods.sort(key=score)
    return prods[:limit]


# ---------------------------------------------------------------------------
# Session state / coupon
# ---------------------------------------------------------------------------
def get_state(session: Session, session_id: str) -> SessionState:
    st = session.get(SessionState, session_id)
    if st is None:
        # The SPA fires /api/cart and /api/wishlist in parallel on first load; guard against
        # two requests creating the same session row at once.
        try:
            st = SessionState(session_id=session_id, coupon_code="", flow={})
            session.add(st)
            session.commit()
            session.refresh(st)
        except IntegrityError:
            session.rollback()
            st = session.get(SessionState, session_id)
            if st is None:
                st = SessionState(session_id=session_id, coupon_code="", flow={})
                session.add(st)
                session.commit()
                session.refresh(st)
    return st


def save_state(session: Session, st: SessionState) -> SessionState:
    from sqlalchemy.orm.attributes import flag_modified

    st.updated_at = utcnow()
    # `flow` is a JSON dict that callers often mutate in place — mark it dirty explicitly.
    flag_modified(st, "flow")
    session.add(st)
    session.commit()
    session.refresh(st)
    return st


def normalized_coupon(code: str | None) -> str:
    return (code or "").strip().upper()


# ---------------------------------------------------------------------------
# Cart
# ---------------------------------------------------------------------------
def _cart_rows(session: Session, session_id: str) -> list[tuple[CartItem, Product]]:
    rows = session.exec(select(CartItem).where(CartItem.session_id == session_id)).all()
    out: list[tuple[CartItem, Product]] = []
    for ci in rows:
        p = session.get(Product, ci.product_id)
        if p:
            out.append((ci, p))
    out.sort(key=lambda x: (x[1].featured_rank, x[0].id or 0))
    return out


def cart_state(session: Session, session_id: str) -> dict[str, Any]:
    st = get_state(session, session_id)
    rows = _cart_rows(session, session_id)
    items = []
    subtotal = 0
    count = 0
    for ci, p in rows:
        line_total = p.price * ci.quantity
        subtotal += line_total
        count += ci.quantity
        items.append({
            "slug": p.slug,
            "name": p.name,
            "title": p.name,
            "brand": p.brand,
            "image": p.image,
            "price": p.price,
            "mrp": p.mrp,
            "quantity": ci.quantity,
            "line_total": line_total,
            "stock": p.stock,
        })
    coupon = normalized_coupon(st.coupon_code)
    coupon_valid = coupon in settings.coupons and subtotal > 0
    discount = round(subtotal * settings.coupon_percent / 100) if coupon_valid else 0
    if coupon and not coupon_valid and subtotal > 0:
        # Coupon belongs to a previous cart contents / unknown code: clear it quietly.
        st.coupon_code = ""
        save_state(session, st)
        coupon = ""
    shipping = 0 if (subtotal >= settings.free_shipping_threshold or subtotal == 0) else settings.shipping_fee
    total = max(0, subtotal - discount + shipping)
    return {
        "items": items,
        "count": count,
        "subtotal": subtotal,
        "discount": discount,
        "coupon": coupon,
        "coupon_percent": settings.coupon_percent if coupon_valid else 0,
        "shipping": shipping,
        "free_shipping_threshold": settings.free_shipping_threshold,
        "total": total,
        "available_coupons": sorted(settings.coupons),
    }


def add_to_cart(session: Session, session_id: str, slug: str, quantity: int = 1) -> tuple[bool, str, dict[str, Any]]:
    p = get_product(session, slug)
    if p is None:
        return False, "I couldn't find that watch in our collection.", cart_state(session, session_id)
    if p.stock <= 0:
        return False, f"Sorry, {p.name} is currently out of stock.", cart_state(session, session_id)
    quantity = max(1, min(int(quantity or 1), 10, p.stock))
    existing = session.exec(
        select(CartItem).where(CartItem.session_id == session_id, CartItem.product_id == p.id)
    ).first()
    if existing:
        existing.quantity = min(10, p.stock, existing.quantity + quantity)
        session.add(existing)
    else:
        session.add(CartItem(session_id=session_id, product_id=p.id, quantity=quantity))
    session.commit()
    return True, f"Added {p.name} to your bag.", cart_state(session, session_id)


def update_cart_item(session: Session, session_id: str, slug: str, quantity: int) -> tuple[bool, str, dict[str, Any]]:
    p = get_product(session, slug)
    if p is None:
        return False, "That watch is not in our catalog.", cart_state(session, session_id)
    ci = session.exec(
        select(CartItem).where(CartItem.session_id == session_id, CartItem.product_id == p.id)
    ).first()
    if ci is None:
        return False, f"{p.name} isn't in your bag right now.", cart_state(session, session_id)
    quantity = max(1, min(int(quantity), 10, max(p.stock, 1)))
    ci.quantity = quantity
    session.add(ci)
    session.commit()
    return True, f"Updated {p.name} quantity to {quantity}.", cart_state(session, session_id)


def remove_from_cart(session: Session, session_id: str, slug: str) -> tuple[bool, str, dict[str, Any]]:
    p = get_product(session, slug)
    if p is None:
        return False, "That watch is not in our catalog.", cart_state(session, session_id)
    ci = session.exec(
        select(CartItem).where(CartItem.session_id == session_id, CartItem.product_id == p.id)
    ).first()
    if ci is None:
        return False, f"{p.name} isn't in your bag.", cart_state(session, session_id)
    session.delete(ci)
    session.commit()
    return True, f"Removed {p.name} from your bag.", cart_state(session, session_id)


def clear_cart(session: Session, session_id: str) -> dict[str, Any]:
    for ci in session.exec(select(CartItem).where(CartItem.session_id == session_id)).all():
        session.delete(ci)
    st = get_state(session, session_id)
    st.coupon_code = ""
    save_state(session, st)
    session.commit()
    return cart_state(session, session_id)


def apply_coupon(session: Session, session_id: str, code: str) -> tuple[bool, str, dict[str, Any]]:
    code = normalized_coupon(code)
    state = cart_state(session, session_id)
    if code not in settings.coupons:
        return False, f"Coupon {code or 'code'} isn't valid. Try {', '.join(sorted(settings.coupons))}.", state
    if not state["items"]:
        return False, "Add a watch to your bag first, then apply the coupon.", state
    st = get_state(session, session_id)
    st.coupon_code = code
    save_state(session, st)
    new_state = cart_state(session, session_id)
    return True, f"Coupon {code} applied — {settings.coupon_percent}% off your order!", new_state


def remove_coupon(session: Session, session_id: str) -> dict[str, Any]:
    st = get_state(session, session_id)
    st.coupon_code = ""
    save_state(session, st)
    return cart_state(session, session_id)


# ---------------------------------------------------------------------------
# Wishlist
# ---------------------------------------------------------------------------
def wishlist_state(session: Session, session_id: str) -> dict[str, Any]:
    rows = session.exec(select(WishlistItem).where(WishlistItem.session_id == session_id)).all()
    items: list[dict[str, Any]] = []
    for wi in rows:
        p = session.get(Product, wi.product_id)
        if p:
            item = catalog.serialize_product(p)
            item["added_at"] = wi.added_at.isoformat() if wi.added_at else ""
            items.append(item)
    items.sort(key=lambda x: x.get("added_at") or "", reverse=True)
    return {"items": items, "count": len(items), "slugs": [i["slug"] for i in items], "total": sum(i["price"] for i in items)}


def toggle_wishlist(session: Session, session_id: str, slug: str) -> tuple[bool, str, bool, dict[str, Any]]:
    p = get_product(session, slug)
    if p is None:
        return False, "I couldn't find that watch in our catalog.", False, wishlist_state(session, session_id)
    existing = session.exec(
        select(WishlistItem).where(WishlistItem.session_id == session_id, WishlistItem.product_id == p.id)
    ).first()
    if existing:
        session.delete(existing)
        session.commit()
        return True, f"Removed {p.name} from your wishlist.", False, wishlist_state(session, session_id)
    session.add(WishlistItem(session_id=session_id, product_id=p.id))
    session.commit()
    return True, f"Saved {p.name} to your wishlist.", True, wishlist_state(session, session_id)


def remove_wishlist(session: Session, session_id: str, slug: str) -> tuple[bool, str, dict[str, Any]]:
    p = get_product(session, slug)
    if p is None:
        return False, "I couldn't find that watch in our catalog.", wishlist_state(session, session_id)
    wi = session.exec(
        select(WishlistItem).where(WishlistItem.session_id == session_id, WishlistItem.product_id == p.id)
    ).first()
    if wi:
        session.delete(wi)
        session.commit()
    return True, f"{p.name if p else 'Watch'} removed from your wishlist.", wishlist_state(session, session_id)


def move_wishlist_to_cart(session: Session, session_id: str, slug: str | None = None) -> tuple[bool, str, dict[str, Any], dict[str, Any]]:
    wl_before = wishlist_state(session, session_id)
    targets = wl_before["slugs"]
    if slug:
        p = get_product(session, slug)
        if p is None or p.slug not in targets:
            return False, "That watch isn't in your wishlist.", cart_state(session, session_id), wl_before
        targets = [p.slug]
    if not targets:
        return False, "Your wishlist is empty — tap the heart on any watch to save it.", cart_state(session, session_id), wl_before
    added = 0
    for s in targets:
        ok, _, _ = add_to_cart(session, session_id, s, 1)
        if ok:
            p = get_product(session, s)
            wi = session.exec(
                select(WishlistItem).where(WishlistItem.session_id == session_id, WishlistItem.product_id == p.id)
            ).first()
            if wi:
                session.delete(wi)
                added += 1
    session.commit()
    cart = cart_state(session, session_id)
    wl = wishlist_state(session, session_id)
    if added == 0:
        return False, "Those watches are out of stock right now.", cart, wl
    msg = "Moved 1 watch to your bag." if added == 1 else f"Moved {added} watches to your bag."
    return True, msg, cart, wl


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------
def normalize_payment(method: str | None) -> str:
    key = (method or "").strip().lower()
    return PAYMENT_ALIASES.get(key, PAYMENT_METHODS.get(method or "", "Cash on Delivery"))


def normalize_phone(phone: str | None) -> str | None:
    digits = re.sub(r"\D", "", phone or "")
    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]
    if digits.startswith("0") and len(digits) == 11:
        digits = digits[1:]
    if re.fullmatch(r"[6-9]\d{9}", digits):
        return digits
    return None


def normalize_pincode(pincode: str | None) -> str | None:
    digits = re.sub(r"\D", "", pincode or "")
    if re.fullmatch(r"\d{6}", digits):
        return digits
    return None


def _next_order_number(session: Session) -> str:
    rows = session.exec(select(Order)).all()
    nums = []
    for o in rows:
        m = re.match(r"WV-(\d+)$", o.order_number or "")
        if m:
            nums.append(int(m.group(1)))
    return f"WV-{max(nums, default=1000) + 1}"


def serialize_order(session: Session, order: Order) -> dict[str, Any]:
    rows = session.exec(select(OrderItem).where(OrderItem.order_id == order.id)).all()
    created = order.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    items = [{
        "slug": i.slug, "name": i.name, "brand": i.brand, "image": i.image,
        "price": i.price, "quantity": i.quantity, "line_total": i.price * i.quantity,
    } for i in rows]
    return {
        "order_number": order.order_number,
        "id": order.order_number,
        "status": order.status,
        "customer_name": order.customer_name,
        "name": order.customer_name,
        "phone": order.phone,
        "address": order.address,
        "city": order.city,
        "pincode": order.pincode,
        "payment_method": order.payment_method,
        "payment_status": order.payment_status,
        "transaction_ref": order.transaction_ref,
        "subtotal": order.subtotal,
        "discount": order.discount,
        "shipping": order.shipping,
        "total": order.total,
        "coupon_code": order.coupon_code,
        "estimated_delivery": order.estimated_delivery,
        "created_at": created.isoformat(),
        "items": items,
        "item_count": sum(i["quantity"] for i in items),
    }


def create_order(session: Session, session_id: str, data: dict[str, Any]) -> tuple[bool, str, dict[str, Any] | None, dict[str, Any]]:
    """Validate + place a simulated order. Returns (ok, error, order, cart_state)."""
    cart = cart_state(session, session_id)
    if not cart["items"]:
        return False, "Your bag is empty — add a watch before placing an order.", None, cart
    name = re.sub(r"\s+", " ", (data.get("name") or "").strip())
    if len(name) < 2:
        return False, "Please share your full name (at least 2 characters).", None, cart
    phone = normalize_phone(data.get("phone"))
    if not phone:
        return False, "Please enter a valid 10-digit Indian mobile number starting with 6-9.", None, cart
    address = re.sub(r"\s+", " ", (data.get("address") or "").strip())
    if len(address) < 5:
        return False, "Please enter your full street address.", None, cart
    city = re.sub(r"\s+", " ", (data.get("city") or "").strip())
    if len(city) < 2:
        return False, "Please enter your city.", None, cart
    pincode = normalize_pincode(data.get("pincode"))
    if not pincode:
        return False, "Please enter a valid 6-digit pincode.", None, cart

    coupon_code_input = normalized_coupon(data.get("coupon_code"))
    if coupon_code_input and coupon_code_input in settings.coupons and coupon_code_input != cart["coupon"]:
        ok, _, cart = apply_coupon(session, session_id, coupon_code_input)
        if not ok:
            return False, "That coupon code isn't valid.", None, cart

    payment_method = normalize_payment(data.get("payment_method"))
    _, payment_status = PAYMENT_METHODS[payment_method]
    txn = ""
    if payment_status.startswith("Paid"):
        prefix = "CARD" if "Card" in payment_method else "UPI"
        txn = f"TXN-{prefix}-{random.randint(100000, 999999)}"
    eta = (date.today() + timedelta(days=4)).strftime("%a, %d %b %Y")
    order = Order(
        order_number=_next_order_number(session),
        session_id=session_id,
        customer_name=name,
        phone=phone,
        address=address,
        city=city,
        pincode=pincode,
        payment_method=payment_method,
        payment_status=payment_status,
        transaction_ref=txn,
        subtotal=cart["subtotal"],
        discount=cart["discount"],
        shipping=cart["shipping"],
        total=cart["total"],
        coupon_code=cart["coupon"] or "",
        status="Confirmed",
        estimated_delivery=eta,
    )
    session.add(order)
    session.commit()
    session.refresh(order)
    for item in cart["items"]:
        p = get_product(session, item["slug"])
        session.add(OrderItem(
            order_id=order.id, product_id=p.id if p else None, slug=item["slug"],
            name=item["name"], brand=item["brand"], image=item["image"],
            price=item["price"], quantity=item["quantity"],
        ))
        if p:
            p.stock = max(0, p.stock - item["quantity"])
            session.add(p)
    session.commit()
    clear_cart(session, session_id)
    session.refresh(order)
    return True, f"Order {order.order_number} placed successfully!", serialize_order(session, order), cart_state(session, session_id)


def list_orders(session: Session, session_id: str) -> list[dict[str, Any]]:
    rows = session.exec(
        select(Order).where(Order.session_id == session_id).order_by(Order.created_at.desc(), Order.id.desc())
    ).all()
    return [serialize_order(session, o) for o in rows]


def get_order(session: Session, session_id: str, order_number: str) -> dict[str, Any] | None:
    o = session.exec(
        select(Order).where(Order.order_number == order_number, Order.session_id == session_id)
    ).first()
    return serialize_order(session, o) if o else None


def add_review(session: Session, product: Product, author: str, rating: float, title: str, text: str) -> dict[str, Any]:
    r = Review(product_id=product.id, author=author.strip(), rating=float(rating), title=title.strip(), text=text.strip())
    session.add(r)
    # Update aggregate rating on the product.
    total = product.rating * product.reviews_count + float(rating)
    product.reviews_count += 1
    product.rating = round(total / product.reviews_count, 1)
    session.add(product)
    session.commit()
    session.refresh(r)
    return {
        "id": r.id, "author": r.author, "rating": r.rating, "title": r.title, "text": r.text,
        "verified": False, "date_label": r.created_at.strftime("%b %d, %Y") if r.created_at else "Just now",
        "created_at": (r.created_at or utcnow()).isoformat(),
    }
