"""SQLModel tables + API schemas for WatchVerse."""
from __future__ import annotations

from datetime import datetime, timezone

from pydantic import BaseModel, Field
from sqlmodel import Column, DateTime, Field as SField, JSON, Relationship, SQLModel


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------
class Product(SQLModel, table=True):
    __tablename__ = "products"

    id: int | None = SField(default=None, primary_key=True)
    slug: str = SField(index=True, unique=True)
    name: str
    brand: str = SField(index=True)
    collection: str = "WatchVerse"
    subtitle: str = ""
    category: str = SField(default="Automatic", index=True)
    movement: str = "Automatic"
    gender: str = SField(default="Men", index=True)
    price: int
    mrp: int
    discount_pct: int = 0
    rating: float = 4.5
    reviews_count: int = 0
    occasion: list[str] = SField(default_factory=list, sa_column=Column(JSON))
    tags: list[str] = SField(default_factory=list, sa_column=Column(JSON))
    badge: str = ""
    description: str = ""
    specs: dict = SField(default_factory=dict, sa_column=Column(JSON))
    image: str = ""
    gallery: list[dict] = SField(default_factory=list, sa_column=Column(JSON))
    stock: int = 12
    sku: str = ""
    is_featured: bool = False
    featured_rank: int = 99
    created_at: datetime = SField(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))


class CartItem(SQLModel, table=True):
    __tablename__ = "cart_items"

    id: int | None = SField(default=None, primary_key=True)
    session_id: str = SField(index=True)
    product_id: int = SField(foreign_key="products.id", index=True)
    quantity: int = 1
    added_at: datetime = SField(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))


class WishlistItem(SQLModel, table=True):
    __tablename__ = "wishlist_items"

    id: int | None = SField(default=None, primary_key=True)
    session_id: str = SField(index=True)
    product_id: int = SField(foreign_key="products.id", index=True)
    added_at: datetime = SField(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))


class Order(SQLModel, table=True):
    __tablename__ = "orders"

    id: int | None = SField(default=None, primary_key=True)
    order_number: str = SField(index=True, unique=True)
    session_id: str = SField(index=True)
    customer_name: str
    phone: str
    address: str
    city: str
    pincode: str
    payment_method: str = "Cash on Delivery"
    payment_status: str = "Pay on Delivery"
    transaction_ref: str = ""
    subtotal: int = 0
    discount: int = 0
    shipping: int = 0
    total: int = 0
    coupon_code: str = ""
    status: str = "Confirmed"
    estimated_delivery: str = ""
    created_at: datetime = SField(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"

    id: int | None = SField(default=None, primary_key=True)
    order_id: int = SField(foreign_key="orders.id", index=True)
    product_id: int | None = SField(default=None, foreign_key="products.id")
    slug: str = ""
    name: str = ""
    brand: str = ""
    image: str = ""
    price: int = 0
    quantity: int = 1


class Review(SQLModel, table=True):
    __tablename__ = "reviews"

    id: int | None = SField(default=None, primary_key=True)
    product_id: int = SField(foreign_key="products.id", index=True)
    author: str
    rating: float = 5.0
    title: str = ""
    text: str = ""
    verified: bool = True
    created_at: datetime = SField(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))


class ChatMessage(SQLModel, table=True):
    __tablename__ = "chat_messages"

    id: int | None = SField(default=None, primary_key=True)
    session_id: str = SField(index=True)
    role: str  # "user" | "assistant"
    content: str = ""
    meta: dict = SField(default_factory=dict, sa_column=Column(JSON))
    created_at: datetime = SField(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))


class SessionState(SQLModel, table=True):
    __tablename__ = "session_states"

    session_id: str = SField(primary_key=True)
    coupon_code: str = ""
    flow: dict = SField(default_factory=dict, sa_column=Column(JSON))
    updated_at: datetime = SField(default_factory=utcnow, sa_column=Column(DateTime(timezone=True)))


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------
class CartAddIn(BaseModel):
    slug: str
    quantity: int = Field(default=1, ge=1, le=10)


class CartUpdateIn(BaseModel):
    quantity: int = Field(ge=1, le=10)


class CouponIn(BaseModel):
    code: str = Field(min_length=2, max_length=32)


class WishlistToggleIn(BaseModel):
    slug: str


class WishlistMoveIn(BaseModel):
    slug: str | None = None


class ReviewIn(BaseModel):
    author: str = Field(min_length=2, max_length=60)
    rating: float = Field(default=5.0, ge=1, le=5)
    title: str = Field(default="", max_length=80)
    text: str = Field(min_length=3, max_length=1200)


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=600)
    page: str | None = None
    product_slug: str | None = None


class OrderIn(BaseModel):
    # Field-level checks live in services.create_order so the API can return
    # friendly, consistent messages for every invalid input.
    name: str = ""
    phone: str = ""
    address: str = ""
    city: str = ""
    pincode: str = ""
    payment_method: str = "Cash on Delivery"
    coupon_code: str | None = None
