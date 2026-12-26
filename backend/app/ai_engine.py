"""Hybrid WatchVerse AI engine.

Deterministic NLU + services execute every action (search, cart, wishlist,
coupons, in-chat checkout, orders). Ollama qwen2.5-coder:1.5b is used only for
optional natural-language intro phrasing and open-ended Q&A, always with a
deterministic fallback.
"""
from __future__ import annotations

import re
import unicodedata
from typing import Any
from urllib.parse import urlencode

from sqlmodel import Session, desc, select

from . import ai_nlu as nlu
from . import catalog, services
from .ai_llm import RECOMMEND_SYSTEM_PROMPT, RECOMMEND_USER_TEMPLATE, SYSTEM_PROMPT, build_context, ollama
from .config import settings
from .models import ChatMessage, Product

DEFAULT_QUICK = ["Show watches under ₹5,000", "Best gold watches", "My cart", "Wishlist"]
CHECKOUT_STEPS = ["name", "phone", "address", "city", "pincode", "payment"]
STEP_QUESTIONS = {
    "name": "What's your full name?",
    "phone": "What's your 10-digit mobile number?",
    "address": "What's your full delivery address (house/flat, street, area)?",
    "city": "Which city should we deliver to?",
    "pincode": "Your 6-digit pincode?",
    "payment": "How would you like to pay? Choose Cash on Delivery, Credit / Debit Card, or UPI / Mobile Wallet (simulated — no real charge).",
}
STEP_QUICK = {
    "name": ["Cancel"],
    "phone": ["Cancel"],
    "address": ["Cancel"],
    "city": ["Cancel"],
    "pincode": ["Cancel"],
    "payment": ["Cash on Delivery", "Credit / Debit Card", "UPI / Mobile Wallet", "Cancel"],
    "confirm": ["Confirm order", "Cancel"],
}

GREETING_RE = re.compile(
    r"^(?:hi+|hey+|hello+|yo|namaste|namaskar|hola|assalam(?:u)? alaikum|salaam|good (?:morning|afternoon|evening)|"
    r"thanks|thank you|dhanyavad|shukriya|ok thanks|great thanks)\b"
)
SEARCH_WORDS_RE = re.compile(
    r"\b(?:show|search|find|recommend|suggest|browse|list|options?|collections?|watches|watch(?:es)?|"
    r"best|top|gift|gifts|present|under|below|budget|cheap|affordable|new|latest|trending|popular|buy|want|need|"
    r"looking for|chahiye|dekhao|dikhao|dhoondo|khojo|kya hai|ki ache|available|have)\b"
)
REMOVE_RE = re.compile(r"\b(?:remove|delete|take out|drop|hatao|hata|nikal(?:o|do)?|band karo)\b")
QTY_RE = re.compile(r"\b(?:increase|decrease|reduce|badhao|badha|komao|kom|kam kar|plus|minus|qty|quantity|update|change|make it|set)\b")
ADD_RE = re.compile(r"\b(?:add|add to cart|add to bag|add koro|add korun|add kardo|cart e|bag e|cart me|bag me|dal(?:o)?|jodo|kino|kinbo|buy|kharid(?:na|o)?)\b")
CHECKOUT_RE = re.compile(
    r"\b(?:checkout|check out|place (?:the |my |an )?order|order (?:koro|korun|kore dao|confirm|now|place|de|dao)|"
    r"confirm order|proceed to (?:checkout|pay|payment)|pay (?:now|koro|korun|karna|kar do|koro na)|"
    r"start checkout|checkout koro|checkout korun|kinbo|kini|buy now|book koro)\b"
)
SIDE_RE = re.compile(
    r"^(?:show|search|find|recommend|suggest|best|cheapest|top|browse|list|add|remove|delete|clear|empty|apply|"
    r"wishlist|track|my orders?|orders?|go to|open|help|what can you do|under|below|above|over|between)\b"
)
ORDER_TRACK_RE = re.compile(
    r"\b(?:my orders?|order history|order list|previous orders?|past orders?|track(?:ing)?(?: my)? orders?|"
    r"order (?:status|kothay|kahan|kaha)|where(?: s| is)? my order|amar orders?|orders? dekhao|order number)\b"
)
ORDER_NUM_RE = re.compile(r"\bwv[\s-]?(\d{3,6})\b")
ANAPHORA_RE = re.compile(r"\b(?:it|this|that|this one|that one|same|ei|eita|eta|is it|is this|for it)\b")
BUY_NOW_RE = re.compile(r"\b(?:buy now|buy it now|order now|checkout now|book now)\b")
LLM_REC_RE = re.compile(r"\b(?:recommend|suggest|best|top|gift|gifts|ideas?|options?|looking for|need|want|help me (?:find|choose|pick)|which watch|konta|kon ta|suggest koro)\b")
COUPON_CODE_RE = re.compile(r"\b(?:timeless\s?10|verse\s?10)\b")
COUPON_WORD_RE = re.compile(r"\b(?:coupon|promo(?: code)?|discount code|kupon|offer code|promo code)\b")

FEATURE_HAY = {
    "gold": r"\bgold", "rose gold": r"rose gold|rosegold", "green": r"\bgreen\b|\bemerald\b",
    "blue": r"\bblue\b|\bocean\b", "black": r"\bblack\b|\bobsidian\b|\bnoir\b",
    "leather": r"\bleather\b|\balligator\b", "steel": r"\bsteel\b|\bstainless\b",
    "ceramic": r"\bceramic\b", "bronze": r"\bbronze\b", "mesh": r"\bmesh\b|\bmilanese\b",
    "sapphire": r"\bsapphire\b", "automatic": r"\bautomatic\b", "chronograph": r"\bchronograph\b|\bchrono\b",
    "quartz": r"\bquartz\b", "smart": r"\bsmart\b|\bamoled\b|\bbt calling\b|\bbluetooth calling\b|\bgps\b",
    "diver": r"\bdiver\b|\b300m\b|\bdiving\b", "slim": r"\bslim\b|\b4 4mm\b|\bthin\b",
    "dress": r"\bdress\b", "premium": r"\bpremium\b|\bluxury\b", "luminous": r"\bluminous\b|\blume\b",
    "gmt": r"\bgmt\b|\bworldtimer\b|\bworldtime\b", "open-heart": r"\bskeleton\b|\bopen heart\b",
}

FAQ_RULES: list[tuple[str, re.Pattern, str]] = [
    ("faq_shipping", re.compile(
        r"\b(?:ship(?:ping|ped)?|deliver(?:y|ed|ies|able)?|kitne din|koto din|kobe|kakhon|how long|"
        r"free delivery|shipping charge|delivery charge|do you deliver|deliver to|cod available|pouchabe)\b"),
     "Insured shipping is complimentary across India, with priority handling on orders over ₹25,000. "
     "Orders are dispatched within 24 hours and usually arrive in 2–4 business days — tracking is shared on WhatsApp and email."),
    ("faq_warranty", re.compile(r"\b(?:warranty|warrenty|guarantee|servicing|service cent(?:er|re))\b"),
     "WatchVerse timepieces carry a 5-year international warranty covering movement and manufacturing defects; "
     "partner brands include their standard 2-year international warranty. Servicing and ultrasonic cleaning are complimentary at boutiques."),
    ("faq_returns", re.compile(r"\b(?:returns?|refund|exchange|replace(?:ment)?|money back|wapas|7 day)\b"),
     "We offer 14-day easy returns and exchanges on unworn watches in original packaging. Refunds are processed to the original "
     "payment method within 5–7 business days after pickup (simulated in this demo)."),
    ("faq_emi", re.compile(r"\b(?:emi|install?ments?|monthly payment|no cost emi)\b"),
     "No-cost EMI is available on major credit cards for orders above ₹10,000 (3, 6, 9 or 12 months). "
     "In this demo, checkout supports Cash on Delivery, Card and UPI/Wallet — all simulated, with no real charge."),
    ("faq_payment", re.compile(
        r"\b(?:payment methods?|payment options?|how (?:can|do) i pay|how to pay|pay by|can i pay with|"
        r"upi available|card accepted|net ?banking|payment mode)\b"),
     "You can pay by Cash on Delivery, Credit/Debit Card, or UPI / Mobile Wallet. Payments in this demo are simulated — "
     "no real money is charged, and pre-paid orders show a mock transaction reference."),
    ("faq_authentic", re.compile(r"\b(?:authentic(?:ity)?|genuine|original|real|certified|warranty card)\b"),
     "Every watch is 100% authentic and sourced directly from official brand partners, and ships with its warranty card, "
     "manual and WatchVerse certificate in signature packaging."),
    ("faq_contact", re.compile(
        r"\b(?:contact|support|customer care|helpline|phone number|email|boutique|showroom|store|timing|hours|"
        r"where are you|located)\b"),
     "You can reach WatchVerse support at support@watchverse.in or +91 1800-123-4567, Monday–Saturday 10am–7pm IST. "
     "We ship to 18,000+ Indian pincodes."),
]

FALLBACK_HELP = (
    "I'm not quite sure about that one. I can help you find watches (try 'show watches under ₹5,000' or "
    "'best gold watches'), manage your bag and wishlist, apply coupons like TIMELESS10, or place an order — "
    "just tell me what you need."
)

OFFTOPIC_HELP = (
    "I'm WatchVerse AI, your watch concierge — watches are my specialty! I can explain movements like automatic vs quartz, "
    "suggest a watch for your budget or occasion, or help with your bag, coupons and orders. What would you like to explore?"
)

NON_WATCH_RE = re.compile(
    r"\b(?:laptops?|computers?|smartphones?|iphones?|android|tablets?|ipads?|tvs?|televisions?|cameras?|headphones?|"
    r"earphones?|earbuds?|speakers?|shoes?|sneakers?|shirts?|t-?shirts?|jeans|jackets?|books?|novels?|movies?|films?|"
    r"songs?|music|pizzas?|burgers?|recipes?|flights?|hotels?|cars?|bikes?|motorcycles?|furniture|sofa|weather|jokes?|"
    r"elections?|president|prime minister|bitcoin|crypto|stocks?)\b"
)

SHOP_CONTEXT_RE = re.compile(
    r"\b(?:watch(?:es)?|wrist|horolog\w*|movement|calib(?:er|re)|automatic|quartz|chronograph|automatic|smart|smartwatch|amoled|bluetooth|gps|"
    r"dial|strap|bracelet|clasp|crystal|sapphire|water|resist\w*|battery|charge|lume|gold|silver|silver|rose|steel|titanium|ceramic|bronze|leather|"
    r"brand|omega|titan|tissot|longines|cartier|montblanc|carrera|seamaster|santos|prx|celestor|sovereign|aurelia|meridian|heritage|noir|abyss|forest|"
    r"gift(?:s|ing)?|present|budget|price\w*|cost|rupee|rs|cheap\w*|premium|luxury|afford\w*|spend|discount|offer|coupon|deal|"
    r"order\w*|deliver\w*|ship\w*|track\w*|return\w*|refund|warranty|service|servicing|emi|pay\w*|cod|cash|upi|card|checkout|bag|cart|wishlist|"
    r"watchverse|watch\s?verse|\bwv\b|store|boutique|brand|website|shopping|"
    r"men'?s?|women'?s?|unisex|wedding|formal|casual|sports?|office|party|anniversary|birthday|husband|wife|father|mother|dad|mom|brother|sister|"
    r"size|mm|fit|care|clean|scratch|repair|authentic\w*|genuine|original|recommend\w*|suggest\w*|which|compare|vs|difference|better|choose|pick|buy|purchase)\b"
)


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _res(intent: str, message: str, *, products: list[Any] | None = None, order: dict | None = None,
         quick_replies: list[str] | None = None, links: list[dict] | None = None,
         navigate: str | None = None, llm: bool = False) -> dict[str, Any]:
    pub: list[dict] = []
    for p in products or []:
        pub.append(p if isinstance(p, dict) else catalog.serialize_product(p))
    return {
        "intent": intent,
        "message": message,
        "products": pub,
        "order": order,
        "quick_replies": quick_replies or [],
        "links": links or [],
        "navigate": navigate,
        "llm": llm,
    }


def _log(session: Session, session_id: str, role: str, content: str, meta: dict | None = None) -> None:
    session.add(ChatMessage(session_id=session_id, role=role, content=content, meta=meta or {}))
    session.commit()


def _history_for_llm(session: Session, session_id: str, limit: int = 4) -> list[dict[str, str]]:
    rows = session.exec(
        select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(desc(ChatMessage.id)).limit(limit)
    ).all()
    out = []
    for r in reversed(rows):
        if r.role in ("user", "assistant") and r.content:
            out.append({"role": r.role, "content": r.content[:280]})
    return out


def get_history(session: Session, session_id: str, limit: int = 60) -> dict[str, Any]:
    rows = session.exec(
        select(ChatMessage).where(ChatMessage.session_id == session_id).order_by(desc(ChatMessage.id)).limit(limit)
    ).all()
    st = session.get(services.SessionState, session_id)
    messages = []
    for r in reversed(rows):
        created = r.created_at
        messages.append({
            "id": r.id, "role": r.role, "content": r.content, "meta": r.meta or {},
            "created_at": created.isoformat() if created else None,
        })
    return {"messages": messages, "flow_active": bool(st and (st.flow or {}).get("type") == "checkout")}


def reset_chat(session: Session, session_id: str) -> dict[str, Any]:
    for m in session.exec(select(ChatMessage).where(ChatMessage.session_id == session_id)).all():
        session.delete(m)
    st = services.get_state(session, session_id)
    st.flow = {}
    services.save_state(session, st)
    session.commit()
    return {"ok": True, "messages": []}


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def handle_chat(session: Session, session_id: str, message: str, *, page: str | None = None,
                product_slug: str | None = None) -> dict[str, Any]:
    raw = (message or "").strip()[:600]
    text = nlu.normalize_text(raw)
    products = services.all_products(session)
    ctx = None
    if product_slug:
        ctx = services.get_product(session, product_slug) or next((p for p in products if p.slug == product_slug), None)
    st = services.get_state(session, session_id)
    history = _history_for_llm(session, session_id, limit=4)
    _log(session, session_id, "user", raw)
    result = _dispatch(session, session_id, raw, text, products, ctx, st, page, product_slug, history)
    # Make sure the latest cart/wishlist is always attached.
    result["cart"] = services.cart_state(session, session_id)
    result["wishlist"] = services.wishlist_state(session, session_id)
    meta = {
        "intent": result["intent"],
        "products": result["products"],
        "order": result["order"],
        "links": result["links"],
        "quick_replies": result["quick_replies"],
        "llm": result.get("llm", False),
    }
    meta = {k: v for k, v in meta.items() if v not in (None, [], False)}
    _log(session, session_id, "assistant", result["message"], meta)
    return result


# ---------------------------------------------------------------------------
# Checkout flow helpers
# ---------------------------------------------------------------------------
def _summary_text(cart: dict[str, Any]) -> str:
    lines = [f"• {i['quantity']} × {i['name']} — ₹{i['line_total']:,}" for i in cart["items"][:4]]
    if len(cart["items"]) > 4:
        lines.append(f"• …and {len(cart['items']) - 4} more item(s)")
    if cart.get("discount"):
        lines.append(f"Coupon {cart['coupon']}: −₹{cart['discount']:,}")
    lines.append(f"Total: ₹{cart['total']:,}")
    return "\n".join(lines)


def _step_question(step: str, data: dict[str, Any], cart: dict[str, Any]) -> str:
    if step == "confirm":
        return f"Order summary:\n{_summary_text(cart)}\nShall I place the order? Reply 'confirm' to place it or 'cancel' to stop."
    return STEP_QUESTIONS[step]


def _first_missing_step(data: dict[str, Any]) -> str:
    for s in CHECKOUT_STEPS:
        if not data.get(s):
            return s
    return "confirm"


def _clean_prefill(raw: str) -> dict[str, str]:
    fields = nlu.extract_checkout_fields(raw)
    clean: dict[str, str] = {}
    if fields.get("name") and nlu.clean_name(fields["name"]):
        clean["name"] = nlu.clean_name(fields["name"]) or fields["name"]
    if fields.get("phone") and nlu.clean_phone(fields["phone"]):
        clean["phone"] = nlu.clean_phone(fields["phone"]) or fields["phone"]
    if fields.get("address") and nlu.clean_address(fields["address"]):
        clean["address"] = nlu.clean_address(fields["address"]) or fields["address"]
    if fields.get("city") and nlu.clean_city(fields["city"]):
        clean["city"] = nlu.clean_city(fields["city"]) or fields["city"]
    if fields.get("pincode") and nlu.clean_pincode(fields["pincode"]):
        clean["pincode"] = nlu.clean_pincode(fields["pincode"]) or fields["pincode"]
    if fields.get("payment") in services.PAYMENT_METHODS:
        clean["payment"] = fields["payment"]
    return clean


def _start_checkout(session: Session, session_id: str, st: Any, raw: str, cart: dict[str, Any],
                    prefix: str = "") -> dict[str, Any]:
    data = _clean_prefill(raw)
    step = _first_missing_step(data)
    st.flow = {"type": "checkout", "step": step, "data": data}
    services.save_state(session, st)
    head = "🛍️ Let's place your order — "
    if cart.get("discount"):
        head += f"{cart['count']} item(s), total ₹{cart['total']:,} after {cart['coupon']} ({cart['coupon_percent']}% off)."
    else:
        head += f"{cart['count']} item(s), total ₹{cart['total']:,}."
    pre = f"{prefix}\n" if prefix else ""
    msg = f"{pre}{head}\n{_step_question(step, data, cart)}"
    return _res("checkout_started", msg, quick_replies=STEP_QUICK[step],
                links=[{"label": "Open checkout page", "url": "/checkout"}])


def _order_success(order: dict[str, Any], cart: dict[str, Any]) -> dict[str, Any]:
    txn = f" ({order['transaction_ref']})" if order.get("transaction_ref") else ""
    msg = (
        f"🎉 Order confirmed! Your order number is {order['order_number']}.\n"
        f"Payment: {order['payment_method']} — {order['payment_status']}{txn}.\n"
        f"Total: ₹{order['total']:,} for {order['item_count']} item(s). Estimated delivery: {order['estimated_delivery']}.\n"
        f"Shipping to {order['customer_name']}, {order['city']} — {order['pincode']}."
    )
    return {
        "intent": "order_placed", "message": msg, "products": [], "order": order, "quick_replies": [
            "Track my orders", "Show watches under ₹5,000", "Best gold watches"],
        "links": [{"label": "Continue shopping", "url": "/watches"}], "navigate": None, "llm": False,
    }


def _checkout_step(session: Session, session_id: str, st: Any, raw: str, text: str, cart: dict[str, Any]) -> dict[str, Any]:
    flow = dict(st.flow or {})
    step = flow.get("step") or "name"
    data = dict(flow.get("data") or {})

    if step == "confirm":
        if nlu.is_confirm(text):
            payload = {**data, "payment_method": data.get("payment")}
            ok, err, order, _cart = services.create_order(session, session_id, payload)
            if ok and order:
                st = services.get_state(session, session_id)
                st.flow = {}
                services.save_state(session, st)
                fresh_cart = services.cart_state(session, session_id)
                return _order_success(order, fresh_cart)
            # Failed (e.g. cart emptied elsewhere)
            if not _cart.get("items"):
                st = services.get_state(session, session_id)
                st.flow = {}
                services.save_state(session, st)
                return _res("checkout_error", err, quick_replies=["Show watches under ₹5,000", "Best gold watches"])
            return _res("checkout_error", f"{err}\nReply 'confirm' to try again or 'cancel' to stop.",
                        quick_replies=STEP_QUICK["confirm"])
        # Let shoppers switch payment method right at the confirmation step.
        if re.search(r"\b(?:pay|use|switch|change)\b", text):
            pay = nlu.extract_payment(raw)
            if pay:
                data["payment"] = pay
                flow["data"] = data
                st.flow = flow
                services.save_state(session, st)
                return _res("checkout", f"Updated payment method to {pay}.\n{_step_question('confirm', data, cart)}",
                            quick_replies=STEP_QUICK["confirm"])
        # Allow quick policy questions while the order summary is awaiting confirmation.
        for _intent, pat, answer in FAQ_RULES:
            if pat.search(text):
                return _res(_intent, f"{answer}\n\nStill checking out — reply 'confirm' to place the order or 'cancel' to stop.",
                            quick_replies=STEP_QUICK["confirm"])
        return _res("checkout", f"Please reply 'confirm' to place the order or 'cancel' to stop.\n{_summary_text(cart)}",
                    quick_replies=STEP_QUICK["confirm"])

    value: str | None = None
    error = ""
    if step == "name":
        pref_name = _clean_prefill(raw).get("name")
        value = nlu.clean_name(pref_name) if pref_name else None
        if not value:
            value = nlu.clean_name(raw)
        error = "I didn't catch your name. Please type your full name (for example, 'Rahul Sharma')."
    elif step == "phone":
        value = nlu.clean_phone(raw)
        error = "Please enter a valid 10-digit Indian mobile number starting with 6–9 (for example, 9876543210)."
    elif step == "address":
        value = nlu.clean_address(raw)
        error = "Please enter your full street address, including house/flat number and area."
    elif step == "city":
        value = nlu.clean_city(raw)
        error = "Which city should we deliver to? For example, 'Mumbai'."
    elif step == "pincode":
        value = nlu.clean_pincode(raw)
        error = "Please enter a valid 6-digit pincode (for example, 400001)."
    elif step == "payment":
        value = nlu.extract_payment(raw)
        error = "Please choose Cash on Delivery, Credit / Debit Card, or UPI / Mobile Wallet (all simulated)."

    if not value:
        return _res("checkout", f"{error}\nType 'cancel' to stop checkout.",
                    quick_replies=[q for q in STEP_QUICK.get(step, ["Cancel"]) if q != "Cancel"] + ["Cancel"])

    data[step] = value
    # Opportunistically capture other details given in the same message (e.g. "Rahul, 9876543210, 12 MG Road, Pune, 411001, cod").
    extra = _clean_prefill(raw)
    for key in ("name", "phone", "address", "city", "pincode", "payment"):
        if key != step and not data.get(key) and extra.get(key):
            data[key] = extra[key]

    next_step = _first_missing_step(data)
    st.flow = {"type": "checkout", "step": next_step, "data": data}
    services.save_state(session, st)
    acks = {
        "name": f"Nice to meet you, {data.get('name', '').split(' ')[0]}!",
        "phone": "Phone number saved.", "address": "Address saved.",
        "city": "City saved.", "pincode": "Pincode saved.",
        "payment": f"Payment method: {data.get('payment')}.",
    }
    msg = f"{acks.get(step, 'Saved.')}\n{_step_question(next_step, data, cart)}"
    return _res("checkout", msg, quick_replies=STEP_QUICK[next_step])


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------
def _dispatch(session: Session, session_id: str, raw: str, text: str, products: list[Product],
              ctx: Product | None, st: Any, page: str | None, product_slug: str | None,
              history: list[dict[str, str]]) -> dict[str, Any]:
    flow = dict(st.flow or {})
    if flow.get("type") == "checkout":
        cart = services.cart_state(session, session_id)
        if not cart["items"]:
            st.flow = {}
            services.save_state(session, st)
            return _res("checkout_cancelled", "Your bag is empty, so I've closed that checkout. Add a watch and say 'checkout' when ready!",
                        quick_replies=["Show watches under ₹5,000", "Best gold watches"], )
        if nlu.is_cancel(text) and len(text.split()) <= 6:
            st.flow = {}
            services.save_state(session, st)
            return _res("checkout_cancelled",
                        "No problem — checkout cancelled. Your bag is saved, so we can pick up right where you left off whenever you're ready.",
                        quick_replies=["My cart", "Checkout", "Show watches under ₹5,000"])

        # Shoppers can ask questions mid-checkout (e.g. "What is your return policy?") without losing the flow.
        step = flow.get("step", "name")
        data = flow.get("data") or {}
        if step in ("name", "address", "city", "confirm") and (
            nlu.is_question(text) or (GREETING_RE.search(text) and not _clean_prefill(raw).get(step))
        ):
            def _keep_going(answer: str) -> str:
                tail = ("Still checking out — reply 'confirm' to place the order or 'cancel' to stop."
                        if step == "confirm" else _step_question(step, data, cart))
                return f"{answer}\n\n{tail}"
            if step == "confirm":
                pay = nlu.extract_payment(raw) if re.search(r"\b(?:pay|use|switch|change|via|with)\b", text) else None
                if pay and pay != data.get("payment"):
                    data["payment"] = pay
                    flow["data"] = data
                    flow["step"] = "confirm"
                    st.flow = flow
                    services.save_state(session, st)
                    return _res("checkout", f"Updated payment method to {pay}.\n{_step_question('confirm', data, cart)}",
                                quick_replies=STEP_QUICK["confirm"])
            for faq_intent, pat, answer in FAQ_RULES:
                if pat.search(text):
                    return _res(faq_intent, _keep_going(answer), quick_replies=STEP_QUICK.get(step, ["Cancel"]))
            if GREETING_RE.search(text) and len(text.split()) <= 3:
                ack = "Hello! 👋 Let's get your order placed." if step != "confirm" else "Hello! 👋 Your order is ready to confirm."
                return _res("checkout", _keep_going(ack), quick_replies=STEP_QUICK.get(step, ["Cancel"]))
            gen = _handle_general(raw, text, products, history)
            gen["message"] = _keep_going(gen["message"])
            gen["quick_replies"] = STEP_QUICK.get(step, ["Cancel"])
            return gen

        if SIDE_RE.search(text) or COUPON_CODE_RE.search(text):
            side = _dispatch_free(session, session_id, raw, text, products, ctx, st, page, product_slug, history)
            step = flow.get("step", "name")
            data = flow.get("data") or {}
            side["message"] = (
                f"{side['message']}\n\nStill checking out — {_step_question(step, data, cart)}"
                if step != "confirm" else
                f"{side['message']}\n\nStill checking out — reply 'confirm' to place the order or 'cancel' to stop."
            )
            side["quick_replies"] = STEP_QUICK.get(step, ["Cancel"])
            return side
        return _checkout_step(session, session_id, st, raw, text, cart)
    return _dispatch_free(session, session_id, raw, text, products, ctx, st, page, product_slug, history)


def _dispatch_free(session: Session, session_id: str, raw: str, text: str, products: list[Product],
                   ctx: Product | None, st: Any, page: str | None, product_slug: str | None,
                   history: list[dict[str, str]]) -> dict[str, Any]:
    cart = services.cart_state(session, session_id)
    aliases = nlu.match_products(text, products) if text else []
    price = nlu.parse_price(text)
    core = price["cleaned"]
    no_alias = nlu.blank_product_mentions(core, products)
    brands = nlu.detect_all_brands(no_alias)
    # Mentioning the store name ("WatchVerse") in a general question shouldn't trigger a catalog search.
    other_brands = [b for b in brands if b != "WatchVerse"]
    feats = nlu.detect_features(no_alias)
    gender, is_gift = nlu.detect_gender(core)
    occasions = nlu.detect_occasions(no_alias)
    sort = nlu.detect_sort(no_alias)
    target: Product | None = aliases[0] if aliases else None
    anaphora = bool(ANAPHORA_RE.search(text)) or len(text.split()) <= 3

    # 0) Bare cancel/stop when nothing is pending --------------------------------
    if re.fullmatch(r"(?:cancel|stop|abort|never\s?mind|exit|quit|nope|nahi|na|thak|band|chhodo)\s*", text):
        return _res("noop", "There's nothing to cancel right now — your bag is saved. Tell me if you'd like to find a watch, view your bag, or start checkout.",
                    quick_replies=DEFAULT_QUICK)

    # 1) Greetings / pleasantries -------------------------------------------
    # Only treat as a greeting when nothing shopping-related is attached (no product, brand, filter or price).
    greeting_only = bool(
        text and GREETING_RE.search(text) and not aliases and not other_brands and not price["matched"]
        and not feats and not gender and not occasions and not sort and not is_gift
    )
    if greeting_only:
        if re.search(r"\b(?:thanks|thank you|dhanyavad|shukriya|shukria)\b", text) and len(text.split()) <= 8:
            return _res("greeting", "You're welcome! 😊 Anything else I can help you with — more watches, your bag, or an order?",
                        quick_replies=DEFAULT_QUICK)
        if len(text.split()) <= 3:
            return _res("greeting",
                        "Hello! 👋 I'm WatchVerse AI, your personal watch concierge. I can find watches by budget, brand or "
                        "style, manage your bag and wishlist, apply coupons, and even place your order. What are you looking for today?",
                        quick_replies=DEFAULT_QUICK)
        # "Hello! What makes WatchVerse special?" → answer as a general Q&A (Ollama with template fallback).
        if SHOP_CONTEXT_RE.search(text):
            return _handle_general(raw, text, products, history)
        return _res("greeting",
                    "Hello! 👋 I'm WatchVerse AI, your personal watch concierge. I can find watches by budget, brand or "
                    "style, manage your bag and wishlist, apply coupons, and even place your order. What are you looking for today?",
                    quick_replies=DEFAULT_QUICK)

    # 2) Help / capabilities --------------------------------------------------
    if re.search(r"^(?:help|commands?|what can you do|how (?:can|do) (?:i|you) (?:use|shop|checkout|get started|find (?:a )?watch)|"
                 r"what do you (?:do|sell)|who are you|about watchverse|ki korte paro|kivabe|tumi ke|what is watchverse)\b", text) or text == "?":
        return _res("help",
                    "I'm WatchVerse AI — here's what I can do:\n"
                    "• Find watches — 'show watches under ₹30,000', 'best gold watches for men', 'gift under 5k'\n"
                    "• Product info — 'tell me about Seamaster Diver 300M', 'compare Sovereign Gold and Noir Chronograph'\n"
                    "• Bag — 'add Aurelia Classic', 'add 2 Noir Chronograph', 'remove Omega', 'my cart', 'clear cart'\n"
                    "• Wishlist — 'add Eclat Rose Gold to wishlist', 'show wishlist', 'move wishlist to cart'\n"
                    "• Coupons — 'apply TIMELESS10' (10% off)\n"
                    "• Checkout — 'checkout' and I'll take your name, phone, address, city, pincode & payment method\n"
                    "• Orders — 'track my order'\n"
                    "You can write in English, Banglish or Bengali.",
                    quick_replies=DEFAULT_QUICK)

    # 2b) Obviously non-watch products/topics (laptop, movie, weather, ...) → instant steer back.
    if (NON_WATCH_RE.search(text) and not aliases and not brands and ctx is None
            and not re.search(r"\b(?:watch(?:es)?|wristwatch|timepiece|ghori|ghadi)\b", text)):
        return _res("offtopic", OFFTOPIC_HELP, quick_replies=DEFAULT_QUICK)

    # 2c) Contextual follow-ups over the last shown list ("add the first one", "wishlist the third one", "দাম কত?")
    follow_res = _try_followup(session, session_id, text, products, aliases=aliases, other_brands=other_brands,
                               price=price, feats=feats, gender=gender, occasions=occasions, sort=sort, is_gift=is_gift,
                               ctx=ctx, cart=cart)
    if follow_res is not None:
        return follow_res

    # 3) Wishlist ---------------------------------------------------------------
    wishlist_res = _try_wishlist(session, session_id, raw, text, target, ctx, aliases, cart)
    if wishlist_res is not None:
        return wishlist_res

    # 3b) Explicit open / navigate commands ("open cart page", "go to checkout", "open Noir Chronograph")
    nav_res = _try_navigation(text, target, aliases)
    if nav_res is not None:
        return nav_res

    # 4) Orders / tracking ------------------------------------------------------
    order_res = _try_orders(session, session_id, raw, text)
    if order_res is not None:
        return order_res

    # 5) Clear cart -------------------------------------------------------------
    if _is_clear_cart(text):
        if not cart["items"]:
            return _res("cart_cleared", "Your bag is already empty. Ready when you are — try 'show watches under ₹5,000'.",
                        quick_replies=DEFAULT_QUICK)
        services.clear_cart(session, session_id)
        return _res("cart_cleared", "Done — I've emptied your bag and removed any coupon. Anything else I can help with?",
                    quick_replies=DEFAULT_QUICK)

    # 6) Cart: view / remove / quantity / add -----------------------------------
    if _is_cart_view(text):
        return _cart_view_response(cart)

    if REMOVE_RE.search(text) and not COUPON_WORD_RE.search(text):
        res = _try_cart_remove(session, session_id, raw, text, aliases, brands, ctx, cart)
        if res is not None:
            return res

    if QTY_RE.search(text):
        res = _try_cart_qty(session, session_id, raw, text, aliases, ctx, cart)
        if res is not None:
            return res

    add_res = _try_cart_add(session, session_id, raw, text, aliases, ctx, cart, st)
    if add_res is not None:
        return add_res

    # 7) Checkout start -----------------------------------------------------------
    if CHECKOUT_RE.search(text) and not ORDER_TRACK_RE.search(text):
        if not cart["items"]:
            featured = [p for p in products if p.is_featured][:3]
            return _res("checkout_empty",
                        "Your bag is empty, so there's nothing to check out yet. Add a watch first — here are a few favourites:",
                        products=featured, quick_replies=["Show watches under ₹5,000", "Best gold watches", "My cart"])
        return _start_checkout(session, session_id, st, raw, cart)

    # 8) Coupons ------------------------------------------------------------------
    coupon_res = _try_coupon(session, session_id, raw, text, cart)
    if coupon_res is not None:
        return coupon_res

    # 9) Compare / product details -------------------------------------------------
    is_compare = bool(re.search(r"\b(?:compare|comparison|vs|versus|difference|which is better|better between)\b", text))
    if is_compare and len(brands) >= 2 and len({p.slug for p in aliases}) < 2:
        picked: list[Product] = []
        for b in brands:
            cand = sorted([p for p in products if p.brand == b], key=lambda p: (p.featured_rank, -p.reviews_count))
            if cand:
                picked.append(cand[0])
        if len(picked) >= 2:
            aliases = picked
    compare_res = _try_compare(aliases, ctx, text, is_compare)
    if compare_res is not None:
        return compare_res

    detail_res = _try_details(aliases, ctx, text, anaphora, cart)
    if detail_res is not None:
        return detail_res

    # 10) FAQ / policies -------------------------------------------------------------
    for intent, pat, answer in FAQ_RULES:
        if pat.search(text):
            return _res(intent, answer, quick_replies=DEFAULT_QUICK)

    # 10b) Concept / how-to questions about watches (answer via Ollama, not product search)
    if (re.search(r"\b(?:difference between|what(?:'s| is) the difference|explain|meaning of|how (?:do|does|should|can|to)\b|"
                  r"what(?:'s| is) (?:a|an|the) (?:automatic|quartz|chronograph|smartwatch|gmt|movement|caliber|calibre))\b", text)
            and not aliases and not brands and not price["matched"] and ctx is None):
        return _handle_general(raw, text, products, history)

    # 11) Search / recommendations / gifts ---------------------------------------------
    has_signal = bool(aliases or other_brands or price["matched"] or feats or gender or occasions or sort or is_gift
                      or SEARCH_WORDS_RE.search(text))
    if has_signal and text:
        return _handle_search(session, products, raw, text, aliases=aliases, brands=brands, feats=feats,
                              gender=gender, is_gift=is_gift, occasions=occasions, sort=sort, price=price,
                              core_text=core)

    # 13) General fallback via Ollama (with deterministic fallback) ----------------------
    return _handle_general(raw, text, products, history)


# ---------------------------------------------------------------------------
# Contextual follow-ups over the last shown product list
# ---------------------------------------------------------------------------
FOLLOW_REF_RE = re.compile(
    r"\b(?:it|its|it's|this|that|these|those|same|this one|that one|the one|ei|eita|eta|oita|sheta|is it|is this|for it)\b"
)
FOLLOW_BLOCK_RE = re.compile(
    r"\b(?:orders?|track|tracking|coupon|promo|remove|delete|hatao|nikal|clear|empty|compare|comparison|vs|versus|"
    r"help|thanks|thank|take out)\b"
)


def _shown_lists(session: Session, session_id: str, products: list[Product], scan: int = 16) -> list[list[Product]]:
    """Product cards rendered in recent assistant replies, newest first."""
    rows = session.exec(
        select(ChatMessage).where(ChatMessage.session_id == session_id, ChatMessage.role == "assistant")
        .order_by(desc(ChatMessage.id)).limit(scan)
    ).all()
    by_slug = {p.slug: p for p in products}
    out: list[list[Product]] = []
    for r in rows:
        meta = r.meta or {}
        listed: list[Product] = []
        seen: set[str] = set()
        for item in meta.get("products") or []:
            slug = item.get("slug") if isinstance(item, dict) else (item if isinstance(item, str) else None)
            if slug and slug in by_slug and slug not in seen:
                seen.add(slug)
                listed.append(by_slug[slug])
        if listed:
            out.append(listed)
    return out


def _try_followup(session: Session, session_id: str, text: str, products: list[Product], *,
                  aliases: list[Product], other_brands: list[str], price: dict[str, Any], feats: set[str],
                  gender: str | None, occasions: list[str], sort: str | None, is_gift: bool,
                  ctx: Product | None, cart: dict[str, Any]) -> dict[str, Any] | None:
    """Resolve 'add it', 'wishlist the third one', 'show me the second one', 'দাম কত?' against the last list."""
    if not text or aliases or other_brands or price["matched"] or feats or gender or occasions or sort or is_gift:
        return None
    if CHECKOUT_RE.search(text) or BUY_NOW_RE.search(text) or _is_clear_cart(text) or FOLLOW_BLOCK_RE.search(text):
        return None
    ordinal = nlu.parse_ordinal(text)
    anaph = bool(FOLLOW_REF_RE.search(text))
    # Short "price/details?" questions ("দাম কত?", "details?", "show me the specs") refer to the watch just shown.
    searchy = bool(re.search(
        r"\b(?:find|recommend|suggest|under|below|above|over|best|cheap(?:est)?|top|gift|watches?|men|women|gold|silver|"
        r"steel|leather|automatic|smart|chronograph|for)\b", text))
    short_q = bool(re.search(
        r"\b(?:price|daam|dam|dami|rate|koto|cost|kemon|how much|details?|specs?|about)\b", text)
    ) and len(text.split()) <= 5 and not searchy
    if ctx is not None and ordinal is None:
        return None  # on a product page the existing context handlers know better
    if ordinal is None and not anaph and not short_q:
        return None
    wl_action = bool(re.search(
        r"\b(?:wish\s?list|wishlist|wishlisted|favourites?|favorites?|favourite|favorite|heart|save|saved)\b", text))
    cart_word = bool(re.search(r"\b(?:cart|bag|basket)\b", text))
    add_action = bool(ADD_RE.search(text)) or bool(re.search(r"\b(?:put|drop|toss|grab|take)\b", text))
    detail_q = bool(re.search(
        r"\b(?:details?|specs?|specifications?|features?|about|tell me|info|information|describe|description|reviews?|"
        r"rating|stock|available|in stock|how much|price|daam|dam|dami|rate|koto|cost|kemon)\b", text))
    if ordinal is None and not (wl_action or add_action or detail_q or short_q):
        return None

    lists = _shown_lists(session, session_id, products)
    if not lists:
        return None
    listed: list[Product] = []
    if ordinal is None:
        listed = lists[0]  # anaphora → the reply just shown (even if it was a single product)
    else:
        # Ordinals refer to the latest multi-item list; single-card replies are details / actions.
        for cand in lists:
            if len(cand) >= 2 and (ordinal == -1 or 0 <= ordinal < len(cand)):
                listed = cand
                break
        if not listed:
            for cand in lists:
                if ordinal == -1 or 0 <= ordinal < len(cand):
                    listed = cand
                    break
        if not listed:
            ref = next((c for c in lists if len(c) >= 2), lists[0])
            n = len(ref)
            return _res("followup",
                        f"I only showed {n} watch{'es' if n != 1 else ''} in the last list — tell me which one you meant, "
                        f"or ask me to show more.",
                        products=ref[:6], quick_replies=["Show me the first one", "Show watches under ₹5,000", "My cart"])
    if ordinal == -1:
        p = listed[-1]
    elif ordinal is not None:
        p = listed[ordinal]
    else:
        p = listed[0]

    if wl_action and not (cart_word and not re.search(r"wish", text)):
        wl = services.wishlist_state(session, session_id)
        if p.slug in wl["slugs"]:
            return _res("wishlist_add", f"{p.name} is already in your wishlist. ❤️", products=[p],
                        quick_replies=["Show wishlist", "Move wishlist to cart", "My cart"])
        ok, _, _, _ = services.toggle_wishlist(session, session_id, p.slug)
        msg = f"Saved {p.name} to your wishlist. ❤️" if ok else "Nothing to save right now."
        if ok:
            msg += " Say 'move wishlist to cart' whenever you're ready."
        return _res("wishlist_add", msg, products=[p],
                    quick_replies=["Show wishlist", "Move wishlist to cart", "My cart"])

    if add_action or (cart_word and re.search(r"\b(?:add|put|dal(?:o)?|jodo|de|dao)\b", text)):
        quantity = nlu.parse_quantity(text) or 1
        ok, msg, fresh = services.add_to_cart(session, session_id, p.slug, quantity)
        if not ok:
            return _res("cart_add", msg, products=[p], quick_replies=["Show watches under ₹5,000", "Best gold watches"])
        msg += f"\nYour bag now has {fresh['count']} item(s), subtotal ₹{fresh['subtotal']:,}."
        return _res("cart_add", msg, products=[p], quick_replies=["Checkout", "View cart", "Show watches under ₹5,000"],
                    links=[{"label": "Open bag & checkout", "url": "/checkout"}])

    details = _try_details([p], None, text, True, cart)
    if details is not None:
        return details
    msg = (f"Here's the {p.name} by {p.brand} — ₹{p.price:,} ({p.discount_pct}% off, MRP ₹{p.mrp:,}). "
           f"{p.category} • {p.gender} • {p.rating}★ ({p.reviews_count:,} reviews). Tap + Add to put it in your bag.")
    return _res("product", msg, products=[p],
                quick_replies=[f"Add {p.name} to cart", f"Add {p.name} to wishlist", "My cart"],
                links=[{"label": "View full details", "url": f"/watches/{p.slug}"}])


# ---------------------------------------------------------------------------
# Wishlist
# ---------------------------------------------------------------------------
def _try_wishlist(session: Session, session_id: str, raw: str, text: str, target: Product | None,
                  ctx: Product | None, aliases: list[Product], cart: dict[str, Any]) -> dict[str, Any] | None:
    has_wl = bool(re.search(r"\b(?:wish\s?list|wishlist|wishlisted|saved watches|saved items?|favourites?|favorites?|favourite list)\b", text))
    if not has_wl:
        return None
    # "open wishlist page" / "go to wishlist" are navigation commands, not list requests.
    if re.match(r"^\s*(?:open|go to|goto|take me to|navigate to|visit|show me the page)\b", text):
        return None
    wl = services.wishlist_state(session, session_id)
    move_words = bool(re.search(r"\b(?:move|shift|transfer)\b", text)) or bool(re.search(r"wishlist.*\b(?:to|theke|se|into)\b.*\b(?:cart|bag)\b", text))
    remove_words = bool(re.search(r"\b(?:remove|delete|hatao|hata|nikal|take out|drop|clear|empty)\b", text))
    add_words = bool(re.search(r"\b(?:add|save|put|heart|toggle|rakho|rakh|koro|korun|e add|te add)\b", text))
    showing = bool(re.search(r"\b(?:show|view|see|list|dekhao|dikhao|what(?: s| is)? in|display)\b", text))

    if move_words:
        slug = target.slug if target else None
        ok, msg, new_cart, new_wl = services.move_wishlist_to_cart(session, session_id, slug)
        return _res("wishlist_move", msg, quick_replies=["View cart", "Checkout", "Show wishlist"] if ok else DEFAULT_QUICK)

    chosen_list: list[Product] = []
    for p in (aliases or ([ctx] if ctx is not None and (remove_words or add_words or len(raw.split()) <= 6) else [])):
        if p is not None and p not in chosen_list:
            chosen_list.append(p)
    chosen = chosen_list[0] if chosen_list else None

    if remove_words and chosen_list:
        removed: list[Product] = []
        missing: list[Product] = []
        for p in chosen_list:
            if p.slug in wl["slugs"]:
                services.remove_wishlist(session, session_id, p.slug)
                removed.append(p)
            else:
                missing.append(p)
        if not removed:
            return _res("wishlist_remove", f"{missing[0].name} isn't in your wishlist right now.",
                        quick_replies=["Show wishlist", "Show watches under ₹5,000"])
        names = ", ".join(p.name for p in removed)
        msg = f"Removed {names} from your wishlist." if len(removed) == 1 else f"Removed {len(removed)} watches from your wishlist: {names}."
        if missing:
            msg += f" ({missing[0].name} wasn't in your wishlist.)"
        return _res("wishlist_remove", msg, quick_replies=["Show wishlist", "Show watches under ₹5,000", "My cart"])
    if remove_words:
        if not wl["items"]:
            return _res("wishlist_remove", "Your wishlist is already empty.", quick_replies=DEFAULT_QUICK)
        if re.search(r"\b(clear|empty|all|sob|sab)\b", text):
            for slug in list(wl["slugs"]):
                services.remove_wishlist(session, session_id, slug)
            return _res("wishlist_remove", "Cleared your wishlist.", quick_replies=DEFAULT_QUICK)
        return _res("wishlist_remove", "Which watch should I remove from your wishlist? Try 'remove Noir Chronograph from wishlist'.",
                    quick_replies=["Show wishlist"])

    # Add / save to wishlist (when product(s) are referenced, or explicit "add ... to wishlist")
    if chosen_list and (add_words or target is not None) and not showing:
        saved: list[Product] = []
        already: list[Product] = []
        for p in chosen_list:
            if p.slug in wl["slugs"]:
                already.append(p)
            else:
                ok, _, _, _ = services.toggle_wishlist(session, session_id, p.slug)
                if ok:
                    saved.append(p)
        parts: list[str] = []
        if saved:
            names = ", ".join(p.name for p in saved)
            parts.append(f"Saved {names} to your wishlist. ❤️" if len(saved) == 1 else f"Saved {len(saved)} watches to your wishlist: {names}. ❤️")
        if already:
            names = ", ".join(p.name for p in already)
            parts.append(f"{names} {'is' if len(already) == 1 else 'are'} already in your wishlist. ❤️")
        msg = " ".join(parts) or "Nothing to save right now."
        if saved:
            msg += f" Say 'move wishlist to cart' whenever you're ready."
        return _res("wishlist_add", msg, products=chosen_list[:4],
                    quick_replies=["Show wishlist", "Move wishlist to cart", "My cart"])
    if add_words and not chosen_list:
        featured = [p for p in services.all_products(session) if p.is_featured][:3]
        return _res("wishlist_add", "Which watch should I save? Tell me the name — for example, 'add Noir Chronograph to wishlist'.",
                    products=featured, quick_replies=["Show wishlist"])

    # Default: show wishlist
    if not wl["items"]:
        return _res("wishlist_view",
                    "Your wishlist is empty. Tap the ♥ on any watch, or tell me something like 'add Aurelia Classic to wishlist'.",
                    quick_replies=["Show watches under ₹5,000", "Best gold watches"])
    names = ", ".join(i["name"] for i in wl["items"][:3])
    more = f" and {wl['count'] - 3} more" if wl["count"] > 3 else ""
    return _res("wishlist_view",
                f"Your wishlist has {wl['count']} watch{'es' if wl['count'] != 1 else ''}: {names}{more}. Total value ₹{wl['total']:,}.",
                products=wl["items"][:6],
                quick_replies=["Move wishlist to cart", "Show watches under ₹5,000", "My cart"],
                links=[{"label": "Open wishlist page", "url": "/wishlist"}])


# ---------------------------------------------------------------------------
# Orders / tracking
# ---------------------------------------------------------------------------
def _try_orders(session: Session, session_id: str, raw: str, text: str) -> dict[str, Any] | None:
    if re.search(r"\bcancel (?:my |the |this )?order\b", text):
        return _res("order_cancel_info",
                    "Orders are confirmed instantly and can't be cancelled from chat in this demo. If something's wrong, contact "
                    "support@watchverse.in or +91 1800-123-4567 within 24 hours and we'll help.",
                    quick_replies=["Track my orders", "My cart", "Show watches under ₹5,000"])
    num_m = ORDER_NUM_RE.search(text)
    if not (ORDER_TRACK_RE.search(text) or num_m):
        return None
    orders = services.list_orders(session, session_id)
    if not orders:
        return _res("orders_view", "You haven't placed any orders yet. Once you check out, I'll track them here for you.",
                    quick_replies=["Show watches under ₹5,000", "Best gold watches", "My cart"])
    if num_m:
        wanted = f"WV-{num_m.group(1)}"
        found = next((o for o in orders if o["order_number"].upper() == wanted), None)
        if not found:
            latest = orders[0]
            return _res("orders_view",
                        f"I couldn't find order {wanted}. Your latest order is {latest['order_number']} — {latest['status']}, "
                        f"₹{latest['total']:,}, arriving {latest['estimated_delivery']}.",
                        order=latest, quick_replies=["Track my orders", "My cart"])
        return _res("orders_view",
                    f"Order {found['order_number']} — {found['status']}. {found['item_count']} item(s), ₹{found['total']:,}, "
                    f"{found['payment_method']} ({found['payment_status']}). Estimated delivery: {found['estimated_delivery']}.",
                    order=found, quick_replies=["My cart", "Show watches under ₹5,000"])
    latest = orders[0]
    older = ", ".join(o["order_number"] for o in orders[1:4])
    msg = (f"You have {len(orders)} order{'s' if len(orders) != 1 else ''}. Latest: {latest['order_number']} — {latest['status']}, "
           f"{latest['item_count']} item(s), ₹{latest['total']:,}, arriving {latest['estimated_delivery']}.")
    if older:
        msg += f" Earlier orders: {older}."
    return _res("orders_view", msg, order=latest, quick_replies=["My cart", "Show watches under ₹5,000"])


# ---------------------------------------------------------------------------
# Cart helpers
# ---------------------------------------------------------------------------
def _is_clear_cart(text: str) -> bool:
    if re.search(r"\b(?:clear|empty|khaali|khali|remove all|delete all|muchiye|mite)\b.{0,20}\b(?:cart|bag|basket)\b", text):
        return True
    if re.search(r"\b(?:cart|bag|basket)\b.{0,20}\b(?:clear|empty|khaali|khali|remove all|delete all)\b", text):
        return True
    if re.search(r"\b(?:clear|empty)\b.{0,15}\b(?:everything|all|sob|shob|sab)\b", text):
        return True
    if re.search(r"\b(?:sob|shob|sab)\b.{0,20}\b(?:clear|empty|remove|delete|hatao|bad dao|muchiye|mite)\b", text):
        return True
    return False


def _is_cart_view(text: str) -> bool:
    if not re.search(r"\b(?:cart|bag|basket)\b", text):
        return False
    if re.search(r"\b(?:add|remove|delete|clear|empty|apply|coupon|checkout|buy|increase|decrease|update|move|place|order koro)\b", text):
        return False
    if re.search(r"^(?:show|view|check|see|display|list|tell me|open)?\s*(?:me\s+)?(?:my|the|your)?\s*(?:shopping\s+)?(?:cart|bag|basket)\b", text):
        return True
    if re.search(r"\b(?:cart|bag|basket)\b\s*(?:dekhao|dikhao|show|items?|summary|total|details|status|koto|ki ache)\b", text):
        return True
    if re.search(r"\b(?:show|view|check|see|dekhao|dikhao)\b.{0,24}\b(?:cart|bag|basket)\b", text):
        return True
    if re.search(r"\bwhat(?: s| is)?\s+(?:in|inside)\s+(?:my|the)?\s*(?:cart|bag|basket)\b", text):
        return True
    return False


def _cart_view_response(cart: dict[str, Any]) -> dict[str, Any]:
    if not cart["items"]:
        return _res("cart_view", "Your bag is empty right now. Want me to suggest something? Try 'show watches under ₹5,000' or 'best gold watches'.",
                    quick_replies=DEFAULT_QUICK, links=[{"label": "Browse collection", "url": "/watches"}])
    names = ", ".join(f"{i['quantity']} × {i['name']}" for i in cart["items"][:3])
    more = f" and {len(cart['items']) - 3} more" if len(cart["items"]) > 3 else ""
    msg = f"Your bag has {cart['count']} item(s): {names}{more}."
    if cart.get("discount"):
        msg += f" Subtotal ₹{cart['subtotal']:,}, {cart['coupon']} saves ₹{cart['discount']:,}, total ₹{cart['total']:,}."
    else:
        msg += f" Total ₹{cart['total']:,}. Add TIMELESS10 for 10% off!"
    return _res("cart_view", msg, quick_replies=["Checkout", "Apply TIMELESS10", "Clear cart"],
                links=[{"label": "Open bag & checkout", "url": "/checkout"}])


def _try_cart_add(session: Session, session_id: str, raw: str, text: str, aliases: list[Product],
                  ctx: Product | None, cart: dict[str, Any], st: Any) -> dict[str, Any] | None:
    if not ADD_RE.search(text):
        return None
    targets: list[Product] = list(aliases) if aliases else []
    if not targets and ctx is not None:
        targets = [ctx]
    if not targets:
        # Let browsing-style requests ("buy a watch under 5000", "buy now") flow to search / checkout.
        price_hint = nlu.parse_price(text)
        if price_hint["matched"] or BUY_NOW_RE.search(text) or CHECKOUT_RE.search(text) or re.search(
            r"\b(?:under|below|above|over|between|gift|best|cheapest|show|find|recommend|suggest|watches|"
            r"for (?:men|women|him|her|father|mother|dad|mom|wife|husband|son|daughter))\b", text
        ):
            return None
        featured = [p for p in services.all_products(session) if p.is_featured][:3]
        return _res("cart_add_ask",
                    "Which watch would you like to add? Tell me the name — for example, 'add Aurelia Classic' — or pick one of these favourites:",
                    products=featured, quick_replies=["Show watches under ₹5,000", "Best gold watches"])
    quantity = nlu.parse_quantity(text) or 1
    messages: list[str] = []
    added: list[Product] = []
    for p in targets:
        ok, msg, cart = services.add_to_cart(session, session_id, p.slug, quantity)
        messages.append(msg if ok else f"{p.name}: {msg}")
        if ok:
            added.append(p)
    if not added:
        return _res("cart_add", "\n".join(messages), products=targets, quick_replies=["Show watches under ₹5,000", "Best gold watches"])
    also_checkout = bool(BUY_NOW_RE.search(text) or re.search(r"\b(?:and|then)\s+(?:checkout|place (?:the )?order)\b", text))
    if also_checkout:
        return _start_checkout(session, session_id, st, raw, cart, prefix="\n".join(messages))
    p = added[0]
    msg = "\n".join(messages)
    msg += f"\nYour bag now has {cart['count']} item(s), subtotal ₹{cart['subtotal']:,}."
    return _res("cart_add", msg, products=added if len(added) <= 2 else [],
                quick_replies=["Checkout", "View cart", "Show watches under ₹5,000"],
                links=[{"label": "Open bag & checkout", "url": "/checkout"}])


def _cart_product(session: Session, cart: dict[str, Any], slug: str) -> Product | None:
    for i in cart["items"]:
        if i["slug"] == slug:
            return services.get_product(session, slug)
    return None


def _try_cart_remove(session: Session, session_id: str, raw: str, text: str, aliases: list[Product],
                     brands: list[str], ctx: Product | None, cart: dict[str, Any]) -> dict[str, Any] | None:
    has_cart_word = bool(re.search(r"\b(?:cart|bag|basket)\b", text))
    if not aliases and not has_cart_word and not brands and not (ctx and ctx.slug in [i["slug"] for i in cart["items"]]):
        return None  # e.g. "remove" something unrelated — leave it to other handlers
    if not cart["items"]:
        return _res("cart_remove", "Your bag is already empty, so there's nothing to remove.", quick_replies=DEFAULT_QUICK)

    if aliases:
        # Remove every mentioned product that is actually in the bag.
        in_bag = [p for p in aliases if p.slug in [i["slug"] for i in cart["items"]]]
        if in_bag:
            msgs = []
            for p in in_bag:
                ok, msg, _ = services.remove_from_cart(session, session_id, p.slug)
                msgs.append(msg)
            fresh = services.cart_state(session, session_id)
            msg = " ".join(msgs) + (f" Your bag now has {fresh['count']} item(s), total ₹{fresh['total']:,}." if fresh["items"] else " Your bag is now empty.")
            return _res("cart_remove", msg, quick_replies=["View cart", "Checkout", "Show watches under ₹5,000"] if fresh["items"] else DEFAULT_QUICK,
                        links=[{"label": "Open bag", "url": "/checkout"}] if fresh["items"] else [])
        # Mentioned product not in bag: try brand-level removal next, else report.
        if brands:
            brand_hits = [i for i in cart["items"] if i["brand"] in brands]
            if brand_hits:
                msgs = []
                for i in brand_hits:
                    p = _cart_product(session, cart, i["slug"])
                    if p:
                        ok, msg, _ = services.remove_from_cart(session, session_id, p.slug)
                        msgs.append(msg)
                fresh = services.cart_state(session, session_id)
                msg = " ".join(msgs) + (f" Your bag now has {fresh['count']} item(s), total ₹{fresh['total']:,}." if fresh["items"] else " Your bag is now empty.")
                return _res("cart_remove", msg, quick_replies=["View cart", "Checkout", "Show watches under ₹5,000"] if fresh["items"] else DEFAULT_QUICK)
        return _res("cart_remove", f"{aliases[0].name} isn't in your bag right now.",
                    quick_replies=["View cart", "Show watches under ₹5,000"], links=[{"label": "Open bag", "url": "/checkout"}])

    if brands:
        brand_hits = [i for i in cart["items"] if i["brand"] in brands]
        if not brand_hits:
            return _res("cart_remove", f"You don't have any {' or '.join(brands)} watch in your bag right now.",
                        quick_replies=["View cart", "Show watches under ₹5,000"])
        msgs = []
        for i in brand_hits:
            p = _cart_product(session, cart, i["slug"])
            if p:
                ok, msg, _ = services.remove_from_cart(session, session_id, p.slug)
                msgs.append(msg)
        fresh = services.cart_state(session, session_id)
        msg = " ".join(msgs) + (f" Your bag now has {fresh['count']} item(s), total ₹{fresh['total']:,}." if fresh["items"] else " Your bag is now empty.")
        return _res("cart_remove", msg, quick_replies=["View cart", "Checkout", "Show watches under ₹5,000"] if fresh["items"] else DEFAULT_QUICK,
                    links=[{"label": "Open bag", "url": "/checkout"}] if fresh["items"] else [])

    it_in_bag = [i for i in cart["items"] if ctx and i["slug"] == ctx.slug]
    if ctx and it_in_bag:
        ok, msg, fresh = services.remove_from_cart(session, session_id, ctx.slug)
        if fresh["items"]:
            msg += f" Your bag now has {fresh['count']} item(s), total ₹{fresh['total']:,}."
        return _res("cart_remove", msg, quick_replies=["View cart", "Checkout", "Show watches under ₹5,000"] if fresh["items"] else DEFAULT_QUICK)

    if len(cart["items"]) == 1 and (re.search(r"\b(?:it|this|that)\b", text) or has_cart_word):
        only = cart["items"][0]
        ok, msg, fresh = services.remove_from_cart(session, session_id, only["slug"])
        return _res("cart_remove", f"{msg} Your bag is now empty." if not fresh["items"] else msg,
                    quick_replies=DEFAULT_QUICK if not fresh["items"] else ["View cart", "Checkout"])

    names = ", ".join(i["name"] for i in cart["items"][:3])
    return _res("cart_remove", f"Which watch should I remove? Your bag has: {names}. Try 'remove Noir Chronograph'.",
                quick_replies=["View cart", "Clear cart"])


def _try_cart_qty(session: Session, session_id: str, raw: str, text: str, aliases: list[Product],
                  ctx: Product | None, cart: dict[str, Any]) -> dict[str, Any] | None:
    has_cart_word = bool(re.search(r"\b(?:cart|bag|basket|qty|quantity)\b", text))
    in_bag_slugs = [i["slug"] for i in cart["items"]]
    candidate: Product | None = None
    if aliases:
        candidate = next((p for p in aliases if p.slug in in_bag_slugs), None)
    if candidate is None and ctx is not None and ctx.slug in in_bag_slugs:
        candidate = ctx
    if candidate is None and len(cart["items"]) == 1 and (has_cart_word or re.search(r"\b(?:it|this|that)\b", text)):
        candidate = _cart_product(session, cart, cart["items"][0]["slug"])
    # "make it 2" with no other cue — only when there's exactly one line item
    if candidate is None and len(cart["items"]) == 1 and re.search(r"\b(?:make it|set(?: it)? to|change(?: it)? to|update(?: it)? to)\s*\d+\b", text):
        candidate = _cart_product(session, cart, cart["items"][0]["slug"])
    if candidate is None:
        if has_cart_word or re.search(r"\b(?:make it|set(?: it)? to)\s*\d+\b", text):
            if not cart["items"]:
                return _res("cart_qty", "Your bag is empty — add a watch first and then I can update quantities.", quick_replies=DEFAULT_QUICK)
            names = ", ".join(i["name"] for i in cart["items"][:3])
            return _res("cart_qty", f"Which watch's quantity should I change? Your bag has: {names}.",
                        quick_replies=["View cart"])
        return None
    current = next(i["quantity"] for i in cart["items"] if i["slug"] == candidate.slug)
    qty: int | None = nlu.parse_quantity(text)
    if qty is None:
        m = re.search(r"\b(?:to|make it|set(?: it)? to|update(?: it)? to|change(?: it)? to|=)\s*(\d+)\b", text)
        if m:
            qty = int(m.group(1))
    if qty is None:
        if re.search(r"\b(?:increase|plus|badhao|badha|one more|add one|ek aur)\b", text):
            qty = current + 1
        elif re.search(r"\b(?:decrease|reduce|minus|komao|kom|kam)\b", text):
            qty = current - 1
    if qty is None:
        return _res("cart_qty", f"{candidate.name} is at quantity {current}. Tell me the new quantity, e.g. 'qty 2'.",
                    quick_replies=[f"{i['quantity']} × {i['name']}" for i in cart["items"][:3]] + ["View cart"])
    if qty <= 0:
        services.remove_from_cart(session, session_id, candidate.slug)
        fresh = services.cart_state(session, session_id)
        return _res("cart_qty", f"Removed {candidate.name} from your bag." + (f" Total now ₹{fresh['total']:,}." if fresh["items"] else " Your bag is empty."),
                    quick_replies=["View cart", "Checkout"] if fresh["items"] else DEFAULT_QUICK)
    qty = max(1, min(10, qty))
    ok, msg, fresh = services.update_cart_item(session, session_id, candidate.slug, qty)
    if not ok:
        return _res("cart_qty", msg, quick_replies=["View cart"])
    msg += f" Line total ₹{next(i['line_total'] for i in fresh['items'] if i['slug'] == candidate.slug):,}; bag total ₹{fresh['total']:,}."
    return _res("cart_qty", msg, quick_replies=["Checkout", "View cart", "Apply TIMELESS10"],
                links=[{"label": "Open bag & checkout", "url": "/checkout"}])


# ---------------------------------------------------------------------------
# Coupons
# ---------------------------------------------------------------------------
def _try_coupon(session: Session, session_id: str, raw: str, text: str, cart: dict[str, Any]) -> dict[str, Any] | None:
    code_m = COUPON_CODE_RE.search(text)
    word = bool(COUPON_WORD_RE.search(text)) or bool(re.search(r"\b(?:apply|use)\b.{0,12}\b(?:code|offer|coupon|discount)\b", text))
    explicit_apply = re.match(r"^\s*(?:apply|use|enter|redeem|lagao|laga do)\s+([a-z0-9]{4,16})\b", text)
    if not code_m and not word and not explicit_apply:
        return None
    codes_txt = " or ".join(sorted(settings.coupons))
    if re.search(r"\b(?:remove|delete|hatao|hata|no)\b.{0,15}\b(?:coupon|code|promo|discount)\b", text) or (
        code_m and re.search(r"\b(?:remove|delete|hatao|hata)\b", text)
    ):
        services.remove_coupon(session, session_id)
        return _res("coupon_removed", "Coupon removed. Your bag total is back to the regular price.",
                    quick_replies=["Apply TIMELESS10", "View cart", "Checkout"] if cart["items"] else DEFAULT_QUICK)
    if code_m:
        token = code_m.group(0).replace(" ", "").upper()
        if token == "TIMELESS":
            token = "TIMELESS10"
        ok, msg, fresh = services.apply_coupon(session, session_id, token)
        if ok:
            msg += f" New total: ₹{fresh['total']:,} (you save ₹{fresh['discount']:,})."
        return _res("coupon_apply" if ok else "coupon_invalid", msg,
                    quick_replies=["Checkout", "View cart", "Remove coupon"] if ok else DEFAULT_QUICK,
                    links=[{"label": "Open bag & checkout", "url": "/checkout"}] if ok else [])
    # Coupon mentioned without a clear code — look for an attempted code after apply/use/code.
    m = re.search(r"\b(?:apply|use|enter|coupon|code|promo)\s+([a-z0-9]{4,16})\b", text)
    stop = {"coupon", "code", "promo", "apply", "please", "koro", "korun", "kupon", "discount", "remove", "check", "show", "list", "available"}
    if m and m.group(1) not in stop and m.group(1) not in {"watch", "watches", "cart", "bag"}:
        attempted = m.group(1).upper()
        ok, msg, fresh = services.apply_coupon(session, session_id, attempted)
        if ok:
            return _res("coupon_apply", msg + f" New total: ₹{fresh['total']:,}.", quick_replies=["Checkout", "View cart"])
        return _res("coupon_invalid", msg, quick_replies=["Apply TIMELESS10", "Apply VERSE10", "View cart"])
    applied = f" {cart['coupon']} is already applied ({cart['coupon_percent']}% off)." if cart.get("coupon") else ""
    empty_note = " Add a watch to your bag first, then apply it." if not cart["items"] else ""
    return _res("coupon_info", f"Available coupons: {codes_txt} — each gives {settings.coupon_percent}% off your bag.{applied}{empty_note}",
                quick_replies=["Apply TIMELESS10", "Apply VERSE10", "My cart"])


# ---------------------------------------------------------------------------
# Compare / details
# ---------------------------------------------------------------------------
def _occ_text(p: Product) -> str:
    occ = p.occasion or []
    return ", ".join(occ[:3]) if occ else "everyday wear"


def _try_compare(aliases: list[Product], ctx: Product | None, text: str, is_compare: bool) -> dict[str, Any] | None:
    targets: list[Product] = []
    for p in aliases:
        if p not in targets:
            targets.append(p)
    if is_compare and ctx is not None and ctx not in targets and len(targets) == 1:
        targets.insert(0, ctx)
    if is_compare:
        if len(targets) < 2:
            if not targets and ctx is None:
                if "difference" in text or "meaning" in text:
                    return None  # concept question like "difference between automatic and quartz"
                return _res("compare_ask",
                            "Sure — which two watches should I compare? For example, 'compare Sovereign Gold and Noir Chronograph'.",
                            products=[], quick_replies=["Compare Sovereign Gold and Noir Chronograph", "Compare Omega Seamaster and TAG Heuer Carrera"])
            return _res("compare_ask",
                        "Sure — which two watches should I compare? For example, 'compare Sovereign Gold and Noir Chronograph'.",
                        products=targets[:1], quick_replies=["Compare Sovereign Gold and Noir Chronograph", "Compare Omega Seamaster and TAG Heuer Carrera"])
        a, b = targets[0], targets[1]
        if abs(a.price - b.price) / max(a.price, b.price) > 0.15:
            pick = a if a.price < b.price else b
            other = b if pick is a else a
            reason = f"it costs ₹{other.price - pick.price:,} less"
        elif a.rating != b.rating:
            pick = a if a.rating > b.rating else b
            reason = f"it's rated higher ({pick.rating}★ vs {min(a.rating, b.rating)}★)"
        elif a.reviews_count != b.reviews_count:
            pick = a if a.reviews_count > b.reviews_count else b
            reason = f"it's more popular ({pick.reviews_count:,} reviews)"
        else:
            pick = a if a.discount_pct >= b.discount_pct else b
            reason = f"it has the bigger discount ({pick.discount_pct}% off)"
        msg = (
            f"⚖️ {a.name} vs {b.name}:\n"
            f"• Price: ₹{a.price:,} ({a.discount_pct}% off) vs ₹{b.price:,} ({b.discount_pct}% off)\n"
            f"• Movement: {a.movement} vs {b.movement}\n"
            f"• Style: {a.category}, {a.gender} vs {b.category}, {b.gender}\n"
            f"• Rating: {a.rating}★ ({a.reviews_count:,} reviews) vs {b.rating}★ ({b.reviews_count:,} reviews)\n"
            f"• Best for: {_occ_text(a)} vs {_occ_text(b)}\n"
            f"My pick: {pick.name} — {reason}."
        )
        return _res("compare", msg, products=[a, b],
                    quick_replies=[f"Add {a.name} to cart", f"Add {b.name} to cart", "My cart"],
                    links=[{"label": f"View {a.name}", "url": f"/watches/{a.slug}"},
                           {"label": f"View {b.name}", "url": f"/watches/{b.slug}"}])
    if len(targets) >= 2:
        # "sovereign gold or noir chronograph?" style comparison
        return _try_compare(targets, ctx, text, True)
    return None


def _try_details(aliases: list[Product], ctx: Product | None, text: str, anaphora: bool, cart: dict[str, Any]) -> dict[str, Any] | None:
    detail_words = re.search(
        r"\b(?:details?|specs?|specifications?|features?|about|tell me|info|information|describe|description|reviews?|rating|stock|available|in stock|how much|price|daam|dami|rate|koto|kemon|kemon ache)\b", text)
    if not detail_words:
        return None
    p: Product | None = None
    if aliases:
        p = aliases[0]
    elif ctx is not None and (anaphora or re.search(r"\b(?:this|it|is it|is this)\b", text)):
        p = ctx
    if p is None:
        return None
    specs = catalog.specs_detail(p)
    cart_qty = next((i["quantity"] for i in cart["items"] if i["slug"] == p.slug), 0)
    stock_txt = f"In stock ({p.stock} left)." if p.stock > 0 else "Currently out of stock."
    in_bag = f" You have {cart_qty} in your bag." if cart_qty else ""
    price_only = bool(re.search(r"\b(?:price|daam|dami|rate|koto|how much|cost|kitne|kitna)\b", text)) and not re.search(
        r"\b(?:details?|specs?|specifications?|features?|describe|description|reviews?|rating|about|kemon)\b", text)
    if price_only:
        msg = (f"{p.name} is priced at ₹{p.price:,} (MRP ₹{p.mrp:,}) — {p.discount_pct}% off, so you save ₹{p.mrp - p.price:,}. {stock_txt}{in_bag}")
    else:
        msg = (
            f"{p.name} by {p.brand} — ₹{p.price:,} (MRP ₹{p.mrp:,}, {p.discount_pct}% off).\n"
            f"{p.category} • {p.movement} • {p.gender} • {p.rating}★ from {p.reviews_count:,} reviews.\n"
            f"{p.description}\n"
            f"Specs: {specs['case']}; {specs['dial']}; {specs['strap']}; {specs['glass']}; water resistance {specs['water_resistance']}.\n"
            f"Best for: {_occ_text(p)}. {stock_txt}{in_bag}"
        )
    return _res("details", msg, products=[p],
                quick_replies=[f"Add {p.name} to cart", f"Add {p.name} to wishlist", "My cart"],
                links=[{"label": "View full details", "url": f"/watches/{p.slug}"}])


# ---------------------------------------------------------------------------
# Navigation / open commands
# ---------------------------------------------------------------------------
def _try_navigation(text: str, target: Product | None, aliases: list[Product]) -> dict[str, Any] | None:
    if not re.search(r"^(?:open|go to|goto|take me to|navigate to|show me the page|visit)\b", text):
        return None
    if re.search(r"\bwishlist\b", text):
        return _res("navigate", "Opening your wishlist page now.", quick_replies=["My cart", "Show watches under ₹5,000"], navigate="/wishlist")
    if re.search(r"\b(?:cart|bag|checkout|basket)\b", text):
        return _res("navigate", "Opening your bag & checkout page now.", quick_replies=["Show watches under ₹5,000"], navigate="/checkout")
    if target is not None:
        return _res("navigate", f"Opening the {target.name} page now.", quick_replies=["Add to cart", "Add to wishlist", "My cart"],
                    navigate=f"/watches/{target.slug}")
    if re.search(r"\b(?:watches|collection|collections|shop|store)\b", text) or not text:
        return _res("navigate", "Opening the full WatchVerse collection now.", quick_replies=DEFAULT_QUICK, navigate="/watches")
    if re.search(r"\b(?:home|homepage|main page)\b", text):
        return _res("navigate", "Taking you back to the WatchVerse home page.", quick_replies=DEFAULT_QUICK, navigate="/")
    return None


# ---------------------------------------------------------------------------
# Search
# ---------------------------------------------------------------------------
def _ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def _feature_set(p: Product) -> set[str]:
    specs = p.specs or {}
    name_norm = nlu.normalize_text(p.name)
    hay = nlu.normalize_text(" ".join([
        p.name, p.category, p.movement, p.gender, p.description, " ".join(p.tags or []),
        " ".join(p.occasion or []), " ".join(str(v) for v in specs.values()),
    ]))
    found = {feat for feat, pat in FEATURE_HAY.items() if re.search(pat, hay)}
    # Colour-gold features should match real gold watches, not every "gold accent" mention.
    tags_lower = {t.lower() for t in (p.tags or [])}
    if not ("gold" in tags_lower or "gold" in name_norm.split()):
        found.discard("gold")
    if "rose gold" not in name_norm:
        found.discard("rose gold")
    return found


def _filter_products(products: list[Product], *, brands: list[str] | None = None, category: str | None = None,
                     tag: str | None = None, gender: str | None = None, occasions: list[str] | None = None,
                     min_price: int | None = None, max_price: int | None = None,
                     feats: list[str] | None = None, mode: str = "all") -> list[Product]:
    out: list[Product] = []
    occ_set = {o.lower() for o in (occasions or [])}
    for p in products:
        if brands and p.brand not in brands:
            continue
        if category and p.category.lower() != category.lower():
            continue
        if tag and tag.lower() not in [t.lower() for t in (p.tags or [])]:
            continue
        if gender:
            g = p.gender.lower()
            tags_l = [t.lower() for t in (p.tags or [])]
            if gender == "Unisex":
                if g != "unisex":
                    continue
            elif g == "unisex":
                if gender.lower() not in tags_l:
                    continue
            elif g != gender.lower():
                continue
        if occ_set and not occ_set & {o.lower() for o in (p.occasion or [])}:
            continue
        if min_price is not None and p.price < min_price:
            continue
        if max_price is not None and p.price > max_price:
            continue
        if feats:
            fset = _feature_set(p)
            if mode == "all" and not all(f in fset for f in feats):
                continue
            if mode == "any" and not any(f in fset for f in feats):
                continue
        out.append(p)
    return out


def _sort_products(products: list[Product], sort: str | None) -> list[Product]:
    if sort == "price-asc":
        return sorted(products, key=lambda p: (p.price, p.featured_rank))
    if sort == "price-desc":
        return sorted(products, key=lambda p: (-p.price, p.featured_rank))
    if sort == "rating":
        return sorted(products, key=lambda p: (-p.rating, -p.reviews_count, p.featured_rank))
    if sort == "popularity":
        return sorted(products, key=lambda p: (-p.reviews_count, -p.rating, p.featured_rank))
    if sort == "discount":
        return sorted(products, key=lambda p: (-p.discount_pct, -p.rating, p.featured_rank))
    if sort == "newest":
        return sorted(products, key=lambda p: (-(p.id or 0), p.featured_rank))
    return sorted(products, key=lambda p: (p.featured_rank, p.id or 0))


def _split_feats(feats: set[str]) -> tuple[str | None, str | None, set[str]]:
    soft = set(feats)
    category: str | None = None
    tag: str | None = None
    if "smart" in soft:
        category = "Smart"
        soft.discard("smart")
    if "chronograph" in soft:
        category = "Chronograph"
        soft.discard("chronograph")
    if "quartz" in soft:
        category = "Quartz"
        soft.discard("quartz")
    if "dress" in soft and tag is None and category is None:
        tag = "Dress"
        soft.discard("dress")
    if "premium" in soft and tag is None and category is None:
        tag = "Premium"
        soft.discard("premium")
    # "premium"/"dress" alongside an explicit category still narrow by tag.
    if "dress" in soft and tag is None:
        tag = "Dress"
        soft.discard("dress")
    if "premium" in soft and tag is None:
        tag = "Premium"
        soft.discard("premium")
    return category, tag, soft


def _collection_link(*, brands: list[str], category: str | None, tag: str | None, gender: str | None,
                     occasions: list[str], min_price: int | None, max_price: int | None, sort: str | None) -> str:
    params: list[tuple[str, str]] = []
    if brands:
        params.append(("brands", ",".join(brands)))
    if category:
        params.append(("category", category))
    if tag:
        params.append(("tags", tag))
    if gender:
        params.append(("gender", gender))
    if occasions:
        params.append(("occasion", occasions[0]))
    if min_price is not None:
        params.append(("min_price", str(min_price)))
    if max_price is not None:
        params.append(("max_price", str(max_price)))
    if sort:
        params.append(("sort", sort))
    return "/watches" + (("?" + urlencode(params)) if params else "")


def _postprocess_intro(out: str | None, shown: list[Product], raw: str = "") -> str | None:
    if not out:
        return None
    t = out.strip().strip('"').strip()
    low = t.lower()
    if "```" in t or "http" in low or "recommendation intro" in low or "based on your request" in low:
        return None
    if re.search(r"\n\s*[-*•\d]", t):
        return None
    t = re.sub(r"^(?:here(?:'s| is) (?:a|my) [^:]{0,40}:\s*)", "", t, flags=re.I)
    t = re.sub(r"\s+", " ", t).strip()
    parts = [p for p in re.split(r"(?<=[.!?।])\s+", t) if p]
    t2 = " ".join(parts[:2]).strip()
    if t2 and t2[-1] not in ".!?।":
        ends = list(re.finditer(r"[.!?।]", t2))
        if not ends:
            return None
        t2 = t2[:ends[-1].end()]
    if not (12 <= len(t2) <= 300) or len(t2.split()) > 46:
        return None
    msg_src = nlu.normalize_text(raw)
    allowed: set[str] = {"1", "2", "3", "4", "5", "10"}
    for p in shown[:3]:
        for val in (p.price, p.mrp, p.discount_pct, p.reviews_count):
            allowed.add(str(val))
        allowed.add(f"{p.rating:g}")
        allowed.add(str(p.rating))
        for num in re.findall(r"\d+(?:\.\d+)?", p.name):
            allowed.add(num)
            if "." in num:
                allowed.add(num.rstrip("0").rstrip("."))
    for num in re.findall(r"\d+(?:\.\d+)?", msg_src):
        allowed.add(num)
        if "." in num:
            allowed.add(num.rstrip("0").rstrip("."))
    found = re.findall(r"\d+(?:\.\d+)?", t2.replace(",", ""))
    if any(f not in allowed and f.rstrip("0").rstrip(".") not in allowed for f in found):
        return None
    return t2


def _handle_search(session: Session, products: list[Product], raw: str, text: str, *, aliases: list[Product],
                   brands: list[str], feats: set[str], gender: str | None, is_gift: bool,
                   occasions: list[str], sort: str | None, price: dict[str, Any], core_text: str) -> dict[str, Any]:
    category, tag, soft_set = _split_feats(feats)
    soft_list = sorted(soft_set)
    min_p, max_p = price["min_price"], price["max_price"]
    hard_narrowing = bool(brands or category or tag or gender or occasions or price["matched"] or sort)

    # Exact product mention(s) with no narrowing constraints → show those products.
    if aliases and not hard_narrowing and not soft_list:
        shown = aliases[:6]
        if len(shown) == 1:
            p = shown[0]
            msg = (f"Here's the {p.name} by {p.brand} — ₹{p.price:,} ({p.discount_pct}% off, MRP ₹{p.mrp:,}). "
                   f"{p.category} • {p.gender} • {p.rating}★ ({p.reviews_count:,} reviews). Tap + Add to put it in your bag.")
        else:
            msg = f"Here are the {len(shown)} watches you asked about:"
        qr = [f"Add {shown[0].name} to cart", f"Add {shown[0].name} to wishlist", "My cart"]
        return _res("product", msg, products=shown, quick_replies=qr,
                    links=[{"label": "View full collection", "url": "/watches"}])

    # If the shopper named a product but also gave filters that exclude it, explain that clearly.
    alias_note = ""
    if aliases and hard_narrowing:
        in_budget = [p for p in aliases if (min_p is None or p.price >= min_p) and (max_p is None or p.price <= max_p)]
        if not in_budget and price["matched"]:
            a = aliases[0]
            budget_txt = price["label"] or "that budget"
            alias_note = f"Heads up: {a.name} is ₹{a.price:,}, which is outside {budget_txt} — here are great alternatives instead.\n"

    base = dict(brands=brands or None, category=category, tag=tag, gender=gender, occasions=occasions or None,
                min_price=min_p, max_price=max_p)
    results = _filter_products(products, **base, feats=soft_list or None, mode="all")
    relaxed: str | None = None
    if soft_list and not results:
        results = _filter_products(products, **base, feats=soft_list, mode="any")
        if results:
            relaxed = "any"
    if not results:
        results = _filter_products(products, brands=brands or None, gender=gender, min_price=min_p, max_price=max_p)
        if results:
            relaxed = "relaxed"
    if not results and gender:
        results = _filter_products(products, brands=brands or None, min_price=min_p, max_price=max_p)
        if results:
            relaxed = "relaxed"
    fallback = False
    if not results:
        fallback = True
        pool = _filter_products(products, min_price=min_p, max_price=max_p)
        pool = pool or list(products)
        pool = sorted(pool, key=lambda p: (p.featured_rank, -p.rating))
        results = pool[:4]
        relaxed = "fallback"

    results = _sort_products(results, sort)
    total = len(results)
    shown = results[:6]
    verb = "is" if total == 1 else "are"
    noun = "watch" if total == 1 else "watches"

    pre_words: list[str] = []
    qualifiers: list[str] = []
    if category:
        pre_words.append(category.lower())
    elif tag:
        pre_words.append(tag.lower())
    if brands:
        qualifiers.append("from " + " & ".join(brands))
    if gender and gender != "Unisex":
        qualifiers.append(f"for {gender}")
    if price["label"]:
        qualifiers.append(price["label"])
    if soft_list and relaxed is None:
        qualifiers.append("with " + ", ".join(soft_list))
    noun_phrase = " ".join(pre_words + [noun])
    tail = (" " + " ".join(qualifiers)) if qualifiers else ""

    if fallback:
        msg = f"I couldn't find an exact match for that{(' ' + price['label']) if price['label'] else ''}. Here are some popular picks you might like instead:"
    elif relaxed == "any":
        msg = f"I couldn't match every feature, so here {'is' if total == 1 else 'are'} {total} closest {noun_phrase}{tail}:"
    elif relaxed == "relaxed":
        msg = f"I couldn't match all your filters, but here {verb} {total} {noun_phrase} that come{'s' if total == 1 else ''} close{tail}:"
    elif total > len(shown):
        msg = f"Here {verb} {total} {noun_phrase}{tail} — showing the top {len(shown)}:"
    else:
        msg = f"Here {verb} {total} {noun_phrase}{tail}:"
    msg = alias_note + msg

    want_llm = (is_gift or bool(LLM_REC_RE.search(text))) and not fallback and relaxed is None
    used_llm = False
    if want_llm and shown:
        facts = "\n".join(
            f"- {_ascii(p.name)} by {p.brand} | Rs.{p.price} | {p.category} | {p.gender} | {p.discount_pct}% off"
            for p in shown[:3]
        )
        messages = [
            {"role": "system", "content": RECOMMEND_SYSTEM_PROMPT},
            {"role": "user", "content": RECOMMEND_USER_TEMPLATE.format(message=raw[:180], matches=facts)},
        ]
        out = ollama.chat(messages, max_tokens=84, temperature=0.3)
        cleaned_intro = _postprocess_intro(out, shown, raw)
        if cleaned_intro:
            msg = f"{alias_note}{cleaned_intro}\nTap a card to add a watch to your bag or view details."
            used_llm = True
        else:
            msg += "\nTap a card to add a watch to your bag or view details."
    else:
        msg += "\nTap a card to see details, or tell me to add one to your bag."

    if total <= 2 and shown and not is_gift:
        qr = [f"Add {shown[0].name} to cart", f"Add {shown[0].name} to wishlist", "Compare with another watch"]
        qr = [q for q in qr if q]
    elif is_gift:
        qr = ["Under ₹5,000", "Watches for Women", "Best gold watches", "My cart"]
    else:
        qr = ["Under ₹5,000", "Best gold watches", "My cart"]

    if fallback:
        link = "/watches"
    else:
        link = _collection_link(brands=brands, category=category, tag=tag, gender=gender, occasions=occasions,
                                min_price=min_p, max_price=max_p, sort=sort)
    intent = "gift" if is_gift else (f"recommend_{sort}" if sort else "search")
    return _res(intent, msg, products=shown, quick_replies=qr, llm=used_llm,
                links=[{"label": "View in collection", "url": link}])


# ---------------------------------------------------------------------------
# General Q&A via Ollama
# ---------------------------------------------------------------------------
def _clean_general(text: str) -> str:
    """Tidy tiny-model markdown into chat-friendly plain text."""
    t = text.replace("**", "").replace("__", "").replace("`", "")
    t = re.sub(r"(?m)^\s*#{1,6}\s*", "", t)
    t = re.sub(r"(?m)^\s*[-*•]\s+", "• ", t)
    t = re.sub(r"(?m)^\s*(\d+)[.)]\s+", "• ", t)
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"\n{3,}", "\n\n", t).strip()
    if len(t) > 700:
        cut = t[:700]
        ends = list(re.finditer(r"[.!?।](?:\s|$)", cut))
        t = cut[:ends[-1].end()].strip() if ends else cut.rstrip() + "…"
    elif len(t) > 140 and t[-1] not in ".!?।…\")":
        # Output hit the token limit mid-sentence: keep the last complete sentence.
        ends = list(re.finditer(r"[.!?।](?:\s|$)", t))
        if ends and ends[-1].end() > 60:
            t = t[:ends[-1].end()].strip()
    return t


def _handle_general(raw: str, text: str, products: list[Product], history: list[dict[str, str]]) -> dict[str, Any]:
    if not text.strip():
        return _res("fallback", FALLBACK_HELP, quick_replies=DEFAULT_QUICK)
    if not SHOP_CONTEXT_RE.search(text):
        # Off-topic chit-chat (weather, jokes, etc.) gets an instant friendly steer back to watches.
        return _res("offtopic", OFFTOPIC_HELP, quick_replies=DEFAULT_QUICK, llm=False)
    context = build_context(products)
    messages: list[dict[str, str]] = [{"role": "system", "content": SYSTEM_PROMPT.format(context=context)}]
    for m in history[-4:]:
        messages.append({"role": m["role"], "content": m["content"][:260]})
    messages.append({"role": "user", "content": raw[:500]})
    out = ollama.chat(messages, max_tokens=110, temperature=0.3)
    if out:
        cleaned = re.sub(r"^(?:assistant|watchverse ai)\s*[:\-]\s*", "", out.strip(), flags=re.I)
        cleaned = _clean_general(cleaned)
        if 2 <= len(cleaned) <= 720 and "```" not in cleaned:
            return _res("general", cleaned, quick_replies=DEFAULT_QUICK, llm=True)
    return _res("fallback", FALLBACK_HELP, quick_replies=DEFAULT_QUICK, llm=False)
