<p align="center">
  <img src="docs/banner.png" alt="WatchVerse — AI shopping concierge for luxury watches" width="100%">
</p>

# WatchVerse

WatchVerse is a full-stack watch e-commerce demo: the Stitch/Tailwind prototype UI turned into a working **FastAPI + SQLModel** application with a real AI shopping concierge (**Ollama `qwen2.5-coder:1.5b`**) that understands English, Banglish and Bengali script — and can search the catalogue, answer product questions, manage your bag and wishlist, apply coupons and even take your order inside the chat.

- **Shop**: home, collection (`/watches`) with search + filters + sort + grid/list + quick view, product detail with gallery/specs/reviews/related, cart drawer, wishlist (`/wishlist`), checkout (`/checkout`), orders, 404 page.
- **AI concierge drawer** on every page: welcome state, product cards with **+ Add / View / ♥** buttons, quick-reply chips, typing indicator, history restored after reload, session isolation, reset.
- **Runs offline**: Tailwind, Material Symbols, fonts and all images are vendored under `backend/app/static/` — zero third-party requests at runtime.
- **No real payment gateway**: Cash on Delivery, Card and UPI / Mobile Wallet are simulated; pre-paid orders get a mock transaction reference.
- **Two storage modes**: SQLite by default for local runs, PostgreSQL 16 via Docker Compose.

---



https://github.com/user-attachments/assets/ae2702ab-133b-4216-9a6e-3b103ab4d172

---

## What's inside

| Area | Details |
| --- | --- |
| Catalogue | 20 watches (`backend/app/catalog.py`) across 8 brands (WatchVerse, Omega, TAG Heuer, Longines, Montblanc, Cartier, Tissot, Titan), 4 categories (Automatic, Chronograph, Quartz, Smart), 3 genders, 5 occasions, seeded reviews |
| Pages | `/` home, `/watches` collection, `/watches/{slug}` product detail, `/checkout`, `/wishlist`, styled `404`, `/healthz` |
| Shopping | Cart drawer + `/checkout` bag view, quantity stepper (capped by stock and 10/order), wishlist drawer with Move All, quick view modal, account modal and orders modal, newsletter signup |
| Orders | Simulated COD / Card / UPI-Wallet payments, coupon discount, order history, stock decrement, order status + estimated delivery |
| AI concierge | English + Banglish + Bengali script; search, recommendations, gifts, brand/product questions, compare, price/details, cart, wishlist, coupons, FAQ, in-chat checkout, order tracking |
| Persistence | SQLite (`backend/watchverse.db`) locally; Postgres via Docker. Per-browser guest session (`X-Session-Id` header / `wv_session` cookie) isolates cart, wishlist, orders and chat history |

**Tech stack:** Python 3.12 (Docker image; 3.11+ works locally), FastAPI, SQLModel/SQLAlchemy, Jinja2 templates, vanilla JS (no build step), Tailwind CSS (vendored Play CDN build), PostgreSQL 16 (Docker), Ollama (optional LLM). Dependencies are listed in `backend/requirements.txt`.

---

## Screenshots

All screenshots below are real captures of the running app (local build, seeded catalogue, desktop 1440×1000 @2x). The banner at the top is a designed graphic built from the app's own fonts, colours and product imagery.

**Home** — editorial hero, category tiles and the WatchVerse AI assistant floating in the corner.

![WatchVerse home page](docs/screenshot-home.png)

**AI concierge** — natural-language gift search with in-chat product cards (`+ Add`, `View`, wishlist). Because the drawer remembers the list it just showed, follow-ups like `add the second one` or `দাম কত?` work on the same watches.

<p align="center">
  <img src="docs/screenshot-ai-concierge.png" alt="WatchVerse AI concierge recommending three watches under ₹10,000" width="440">
</p>

**Collection** — search, facets, price ranges, sort, grid/list toggle and quick view across the 20-watch catalogue.

![WatchVerse collection page](docs/screenshot-collection.png)

**Product detail** — gallery, pricing, delivery check, specifications, reviews and related watches.

![WatchVerse product detail page](docs/screenshot-product.png)

---

## Project structure

```
WatchVerse/
├── backend/
│   ├── Dockerfile              # python:3.12-slim image (single uvicorn worker)
│   ├── .dockerignore
│   ├── requirements.txt
│   └── app/
│       ├── main.py             # FastAPI app, page routes, session middleware, lifespan seeding
│       ├── config.py           # pydantic-settings (reads .env from backend/ and repo root)
│       ├── database.py         # engine + create_all (SQLite or Postgres from DATABASE_URL)
│       ├── models.py           # tables (products, reviews, cart, wishlist, orders, chat, session state) + API schemas
│       ├── catalog.py          # 20-product catalogue, seed helpers, serializers
│       ├── services.py         # cart, wishlist, coupons, orders, seeding, session state
│       ├── ai_engine.py        # deterministic NLU/dispatch, follow-up context, FAQ, in-chat checkout
│       ├── ai_nlu.py           # normalisation, Bengali/Banglish vocabulary, price/ordinal parsing
│       ├── ai_llm.py           # Ollama client: status cache, timeouts, circuit breaker, prompt context
│       ├── deps.py             # guest session id dependency
│       ├── seed.py             # `python -m app.seed`
│       ├── routers/            # products, cart, wishlist, orders, chat (+ /api/ai/status)
│       ├── templates/          # Jinja2 pages + partials (generated from tools/, do not hand-edit markup)
│       └── static/
│           ├── css/app.css     # the only style override layer
│           ├── js/             # app.js (runtime, cart/wishlist/AI drawer), home, watches, product, checkout, wishlist
│           ├── images/         # product + editorial imagery
│           └── vendor/         # Tailwind, Material Symbols, Inter/Playfair fonts (offline)
├── tools/
│   ├── build_templates.py      # prototype markup → Jinja2 templates
│   └── prototype_markup/       # script-stripped copies of the prototypes
├── ui page/                    # canonical Stitch/Tailwind prototypes — never modified
├── docs/                       # README banner + real app screenshots
│   ├── banner.png              # 2560×1120 banner built from app fonts, colours and product imagery
│   ├── screenshot-home.png     # home page
│   ├── screenshot-ai-concierge.png  # AI drawer after a gift search
│   ├── screenshot-collection.png    # /watches collection page
│   └── screenshot-product.png       # /watches/midnight-sovereign product detail
├── compose.yml                 # backend + Postgres 16 stack
├── .env.example                # all supported environment variables
├── LICENSE                     # MIT license
└── .gitignore
```

---

## Quick start (local, SQLite)

Requirements: **Python 3.11+** (tested with 3.12). Ollama is optional — the app works without it.

```powershell
# from D:\WatchVerse
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt

cd backend
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Open <http://127.0.0.1:8000>.

- On first start the app creates the tables, seeds the 20 watches and their starter reviews, and serves the AI drawer automatically on the home page.
- The database file is `backend/watchverse.db`. To reset the catalogue, ordering counters and stock, stop the server and delete that file; it is recreated on the next start.
- Seed manually (optional, idempotent): `cd backend; python -m app.seed`.
- To use PostgreSQL for a local run instead of SQLite, set `DATABASE_URL=postgresql+psycopg://watchverse:watchverse@127.0.0.1:5433/watchverse` (the Compose `db` service publishes port 5433) in a root `.env` — see `Configuration`.
- Copy `.env.example` to `.env` in the repo root (or `backend/`) to override any default.

---

## AI concierge (Ollama)

The AI drawer lives bottom-right on every page (auto-opens on `/` with a welcome message, minimizes to a FAB). It is powered by two layers:

1. **Deterministic Python engine (`ai_engine.py` / `ai_nlu.py`)** — the source of truth for every action: search and filtering, product lookup, FAQ, cart, wishlist, coupons, in-chat checkout and order placement. It normalises English, Banglish and Bengali script, so it behaves identically whether or not Ollama is reachable.
2. **Ollama (`qwen2.5-coder:1.5b`)** — optional language polish. When Ollama is up it phrases the intro for recommendation/gift intents and answers general watch Q&A; the deterministic tail (product cards, links, quick replies, totals) is always appended by Python. If Ollama is down, slow or the circuit breaker is open, replies fall back to deterministic templates and the UI keeps working normally.

### Setting up Ollama

```powershell
# install Ollama for Windows/macOS/Linux, then:
ollama pull qwen2.5-coder:1.5b
ollama serve          # usually already running after install; listens on http://127.0.0.1:11434
```

Verify from the app:

```powershell
curl http://127.0.0.1:8000/api/ai/status
```

```json
{
  "ok": true, "enabled": true, "ollama_host": "http://127.0.0.1:11434",
  "model": "qwen2.5-coder:1.5b", "available": true, "model_installed": true,
  "error": null, "breaker_open": false, "ai_enabled": true,
  "coupons": ["TIMELESS10", "VERSE10"]
}
```

- `available: false` simply means replies use the deterministic templates (the UI is unaffected).
- After 3 consecutive Ollama failures the client opens a circuit breaker for 45 s so slow model calls never block every reply (`OLLAMA_BREAKER_FAILURES`, `OLLAMA_BREAKER_COOLDOWN`).
- `AI_ENABLED=false` disables LLM calls entirely; the deterministic engine still handles everything.

### What you can say

| Task | English | Banglish / Bengali |
| --- | --- | --- |
| Gift / recommendation | `Recommend a watch gift under ₹10,000` | `১০ হাজারের নিচে gift watch দেখাও`, `amar jonno ekta gift watch suggest koro under 10000` |
| Filtered search | `show watches under 5000`, `best gold watches for men`, `luxury watches for women` | `৫০ হাজারের নিচে watches দেখাও`, `৩ হাজার থেকে ৫ হাজারের মধ্যে ঘড়ি দেখাও`, `মেয়েদের জন্য সস্তা ঘড়ি আছে?`, `পুরুষদের জন্য সেরা ঘড়ি দেখাও`, `kono watch ache 5000 takar niche?` |
| Cheapest | `cheapest watch` | `সবচেয়ে সস্তা ঘড়ি কোনটা?` |
| Product info | `tell me about Seamaster Diver 300M`, `price of Midnight Sovereign`, `compare Omega vs TAG Heuer` | `midnight sovereign er dam koto?`, `দাম কত?` |
| Cart | `add Aurelia Classic`, `add 2 Noir Chronograph`, `remove Omega`, `my cart`, `clear cart` | `এটা কার্টে যোগ করো`, `midnight sovereign কার্টে যোগ করো`, `আমার কার্টে কি আছে?` |
| Wishlist | `add Eclat Rose Gold to wishlist`, `show wishlist`, `move wishlist to cart` | `wishlist the third one` |
| Coupons | `apply TIMELESS10` | `TIMELESS10 কুপন ব্যবহার করো` |
| Checkout | `checkout` → answer name / phone / address / city / pincode / payment → `confirm` or `cancel` | `চেকআউট করো` |
| Orders | `track my order`, `my orders` | `আমার অর্ডার কোথায়?` |
| Policies / FAQ | `return policy`, `warranty`, `shipping time`, `payment methods`, `EMI`, `contact support` | `রিটার্ন পলিসি কি?`, `ওয়ারেন্টি কত দিনের?`, `ডেলিভারি কত দিনে হয়?`, `পেমেন্ট কিভাবে করব?`, `ইএমআই আছে কি?`, `সাপোর্ট নম্বর কী?` |
| Help / greeting | `what can you do?`, `hello`, `thanks` | `আপনি কে?`, `হ্যালো`, `ধন্যবাদ` |

### Following up on results

The assistant remembers the product lists it showed in your session (stored with each assistant message in `ChatMessage.meta["products"]`), so you can refer back to them:

```text
You:  Recommend a watch gift under ₹10,000
AI:   … 3 cards: Aurelia Classic 40mm · Meridian Chrono 42mm · Minimal Steel 38mm
      Tap a card to add a watch to your bag or view details.

You:  add the second one        → adds Meridian Chrono 42mm (₹4,799) to your bag
You:  wishlist it               → saves Meridian Chrono 42mm to your wishlist
You:  দাম কত?                   → Meridian Chrono 42mm is priced at ₹4,799 (MRP ₹5,999) — 20% off, so you save ₹1,200…
You:  add the last one          → adds Minimal Steel 38mm (₹4,299)
You:  show me the fifth one     → “I only showed 3 watches in the last list — tell me which one you meant…”
```

- **Anaphora** (`it`, `this`, `এটা`) resolve to the most recent product list (single-card replies first).
- **Ordinals** (`first` … `last`, including Bengali ordinals such as `প্রথমটা`, `দ্বিতীয়টা`) resolve against the latest multi-item list that has that position, scanning back over single-card replies.
- Follow-up actions: wishlist words → save to wishlist; `add` / `put` / `grab` / `take` → add to bag and show the checkout link; otherwise price/details questions resolve to the product; anything else shows the product card.
- **Product page context**: on `/watches/{slug}` the drawer sends `page: "product"` and `product_slug`, so `add it`, `দাম কত?`, `tell me about it` refer to the watch being viewed unless a newer multi-item list is active.
- Chat history is restored from `GET /api/chat/history` after a reload (cards re-render with live Add / View / ♥ buttons and rehydrated wishlist state). **Reset** clears the conversation and any in-progress checkout flow, while keeping your bag and wishlist.

---

## Docker Compose (FastAPI + PostgreSQL 16)

`compose.yml` runs two services:

| Service | Image | Host port | Notes |
| --- | --- | --- | --- |
| `backend` | built from `backend/Dockerfile` (`watchverse-backend:latest`) | `8000` (`WV_PORT`) | FastAPI + uvicorn on `0.0.0.0:8000`, health-checked at `/healthz`, talks to Postgres via `DATABASE_URL` |
| `db` | `postgres:16-alpine` | `5433` (`POSTGRES_PORT`) → 5432 | Data persisted in the named volume `watchverse-pgdata`, health-checked with `pg_isready` |

```powershell
# from D:\WatchVerse (Docker Desktop running)
docker compose up -d --build      # build + start; app on http://127.0.0.1:8000
docker compose ps                 # both services should be "Up (healthy)"
docker compose logs -f backend    # follow app logs
docker compose down               # stop, keep Postgres data
docker compose down -v            # stop and wipe the Postgres volume (fresh seed next start)
```

- The backend waits for the Postgres health check, creates the tables and seeds the catalogue on first start (idempotent).
- **Ollama from inside the container**: `OLLAMA_HOST` defaults to `http://host.docker.internal:11434` and the backend maps `host.docker.internal:host-gateway` so the container reaches Ollama on your host. On Docker Desktop (Windows/macOS) this works out of the box. On Linux, start Ollama listening on all interfaces (`OLLAMA_HOST=0.0.0.0 ollama serve`) so containers can connect. If Ollama is unreachable, set `AI_ENABLED=false` or simply leave it — replies fall back to templates.
- Override any value in a root `.env` (see `.env.example`): `WV_PORT`, `WV_DOCKER_OLLAMA_HOST`, `OLLAMA_MODEL`, `AI_ENABLED`, `COUPON_CODES`, `COUPON_PERCENT`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `POSTGRES_PORT`.
- Running the image without Compose (`docker run -p 8000:8000 watchverse-backend:latest`) falls back to SQLite inside the container.

---

## Configuration

All settings are optional environment variables (or `.env` entries). Names are case-insensitive.

| Variable | Default | Purpose |
| --- | --- | --- |
| `DATABASE_URL` | `sqlite:///backend/watchverse.db` | SQLAlchemy URL. Compose sets `postgresql+psycopg://…@db:5432/…` for the backend |
| `OLLAMA_HOST` | `http://127.0.0.1:11434` | Ollama base URL (Compose: `http://host.docker.internal:11434`) |
| `OLLAMA_MODEL` | `qwen2.5-coder:1.5b` | Model used for phrasing / general Q&A |
| `AI_ENABLED` | `true` | `false` disables LLM calls (deterministic engine still active) |
| `OLLAMA_TIMEOUT` | `18` | Seconds to wait for one generation before falling back |
| `OLLAMA_NUM_PREDICT` | `64` | Max generated tokens for intros / Q&A |
| `OLLAMA_NUM_CTX` | `1024` | Context window passed to Ollama |
| `OLLAMA_TEMPERATURE` | `0.35` | Sampling temperature |
| `OLLAMA_BREAKER_FAILURES` | `3` | Consecutive failures before the circuit breaker opens |
| `OLLAMA_BREAKER_COOLDOWN` | `45` | Seconds the breaker stays open |
| `COUPON_CODES` | `VERSE10,TIMELESS10` | Comma-separated demo coupon codes |
| `COUPON_PERCENT` | `10` | Discount percentage applied by coupons |
| `FREE_SHIPPING_THRESHOLD` | `25000` | Free-shipping threshold (₹) |
| `SHIPPING_FEE` | `0` | Flat shipping fee (₹) |
| `WV_PORT` | `8000` | Docker Compose: host port for the app |
| `POSTGRES_USER` / `POSTGRES_PASSWORD` / `POSTGRES_DB` | `watchverse` | Docker Compose: Postgres credentials / database |
| `POSTGRES_PORT` | `5433` | Docker Compose: host port for Postgres |
| `WV_DOCKER_OLLAMA_HOST` | `http://host.docker.internal:11434` | Docker Compose: Ollama URL as seen from the container |

---

## Demo commerce rules

- **Coupons**: `VERSE10` and `TIMELESS10` give 10% off the bag subtotal (`COUPON_CODES` / `COUPON_PERCENT`). Apply in the cart drawer, on `/checkout`, or via the AI (`apply TIMELESS10`). Example: Meridian Chrono ₹4,799 → discount ₹480 → total ₹4,319.
- **Shipping**: complimentary across India; orders over ₹25,000 get priority handling.
- **Payments (simulated — no real gateway, no real charge)**:

  | Method | `payment_status` | `transaction_ref` |
  | --- | --- | --- |
  | Cash on Delivery | `Pay on Delivery` | *(empty)* |
  | Credit / Debit Card | `Paid (simulated)` | `TXN-CARD-<6 digits>` |
  | UPI / Mobile Wallet | `Paid (simulated)` | `TXN-UPI-<6 digits>` |

- **Orders**: numbered `WV-1001`, `WV-1002`, …; new orders start as `Confirmed` with an estimated delivery date 4 days out; placing an order clears the bag and decrements product stock.
- **Returns / exchange**: 14-day easy returns and exchanges on unworn watches in original packaging; refunds to the original payment method within 5–7 business days after pickup (simulated).
- **Warranty**: 5-year international warranty on WatchVerse timepieces (movement and manufacturing defects); partner brands carry their standard 2-year international warranty.
- **Delivery**: dispatched within 24 hours, usually delivered in 2–4 business days; tracking shared on WhatsApp and email.
- **EMI**: no-cost EMI on major credit cards for orders above ₹10,000 (3/6/9/12 months; informational in this demo).
- **Support**: `support@watchverse.in`, `+91 1800-123-4567`, Monday–Saturday 10am–7pm IST; ships to 18,000+ Indian pincodes.
- **Account / newsletter**: the account profile and newsletter signup are stored in the browser (`localStorage`), not on the server.

---

## API reference

All JSON endpoints return `{ "ok": true, ... }` on success and `{ "ok": false, "message": "..." }` on error. Cart, wishlist, orders and chat are scoped to the guest session: send `X-Session-Id: <8–64 chars of [A-Za-z0-9_-]>` or rely on the `wv_session` cookie (the browser runtime stores the id in `localStorage`).

**Pages**

| Method | Path | Description |
| --- | --- | --- |
| GET | `/` | Home page (hero, featured watches, collections, AI drawer auto-opens) |
| GET | `/watches` | Collection page; query params `q`, `category`, `brand`, `gender`, `occasion`, `min_price`, `max_price`, `sort` pre-fill filters |
| GET | `/watches/{slug}` | Product detail; unknown slug → `404` page |
| GET | `/checkout` | Bag view + checkout form + order confirmation (`?view=cart` default) |
| GET | `/wishlist` | Saved watches page |
| GET | `/healthz` | `{"ok": true, "app": "WatchVerse", "status": "healthy"}` |

**Products**

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/products` | List/filter/sort products. Params: `q`, `brands` (or `brand`), `category`, `gender`, `occasions` (or `occasion`), `tags` (or `tag`), `price_ranges`, `min_price`, `max_price`, `price_under`, `featured`, `sort` (`featured`, `popularity`, `rating`, `price-asc`, `price-desc`, `discount`, `newest`), `limit` (≤100), `offset`. Returns `items`, `total`, `facets` |
| GET | `/api/products/{slug}` | `product`, `related`, `reviews`, `review_breakdown` |
| GET | `/api/products/{slug}/related` | `{items, total}` |
| GET | `/api/products/{slug}/reviews` | Reviews list |
| POST | `/api/products/{slug}/reviews` | Add a review (`author`, `rating`, `title`, `text`) |
| GET | `/api/meta` | Brands, categories, genders, occasions, tags, sorts, price ranges, facets, coupons, thresholds |

**Cart**

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/cart` | Cart snapshot: `items`, `count`, `subtotal`, `discount`, `coupon`, `coupon_percent`, `shipping`, `total`, `available_coupons` |
| POST | `/api/cart/items` | `{slug, quantity}` — add (stock-capped) |
| PATCH | `/api/cart/items/{slug}` | `{quantity}` — update (0 removes) |
| DELETE | `/api/cart/items/{slug}` | Remove one line |
| DELETE | `/api/cart` | Clear the bag |
| POST | `/api/cart/coupon` | `{code}` — apply demo coupon |
| DELETE | `/api/cart/coupon` | Remove coupon |

**Wishlist**

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/wishlist` | `{count, items, slugs, total}` |
| POST | `/api/wishlist/toggle` | `{slug}` — add/remove |
| DELETE | `/api/wishlist/items/{slug}` | Remove |
| POST | `/api/wishlist/move` | Move all saved watches to the bag, or pass `{slug}` to move a single item |

**Orders**

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/orders` | `{name, phone, address, city, pincode, payment_method, coupon_code?}` → creates a simulated-payment order and clears the bag |
| GET | `/api/orders` | Order history for the session |
| GET | `/api/orders/{order_number}` | Single order |

**AI**

| Method | Path | Description |
| --- | --- | --- |
| POST | `/api/chat` | `{message, page?, product_slug?}` → `{ok, intent, message, products, links, quick_replies, llm, cart, wishlist}` |
| GET | `/api/chat/history` | `{messages, flow_active, cart, wishlist}` — assistant messages include `meta` (cards, links, chips) used to restore the drawer |
| POST | `/api/chat/reset` | Clear chat history + in-progress checkout flow (bag/wishlist kept) |
| GET | `/api/ai/status` | Ollama reachability, model info, breaker state, coupon list |

---

## Templates, theme & offline UI

- **`ui page/`** holds the canonical Stitch prototypes and is **never edited**.
- **`tools/prototype_markup/`** holds script-stripped copies; **`tools/build_templates.py`** converts them into Jinja2 templates in `backend/app/templates/` (loop/product rendering, partials, 404 page, 14-day return-policy copy, local asset paths).
- Regenerate templates after changing the build script (run from the repo root):

  ```powershell
  python tools\build_templates.py
  ```

- **Styling overrides** live only in `backend/app/static/css/app.css`; page-specific behaviour lives in `backend/app/static/js/*.js` (`app.js` is the shared runtime: session, API helper, cart/wishlist drawers, badges, modals, AI drawer).
- **Offline**: `backend/app/static/vendor/` contains Tailwind, Material Symbols and the Inter/Playfair woff2 fonts; pages reference no CDN or third-party URL.

---

## Verification

The app was verified end-to-end with Playwright (Chrome, `channel="chrome"`, offline: third-party requests aborted and asserted absent, mobile runs at 375×812 with touch enabled) against the local SQLite server, and with an HTTP smoke suite against the Docker Compose stack (FastAPI container + PostgreSQL 16 + host Ollama).

| Suite | Checks | Result |
| --- | --- | --- |
| Home (hero, nav, search, account, newsletter, cart drawer, AI) | 75 | passed |
| Collection (`/watches` filters, sort, grid/list, quick view, search) | 80 | passed |
| Product detail (gallery, qty, cart, wishlist, tabs, reviews, related, AI on product page) | 112 | passed |
| Checkout (bag, coupon, COD / Card / UPI simulated orders, order confirmation) | 92 | passed |
| Wishlist (save, move, move all, persistence, empty state) | 90 | passed |
| 404 + mobile (375×812 across key routes) | 81 | passed |
| AI concierge (HTTP: English/Banglish/Bengali, follow-ups, history, isolation, product context + browser drawer flow) | 135 | passed |
| **Total browser/E2E** | **665** | **all passed** |
| Docker smoke (pages, offline assets, Postgres seed, Ollama via container, Bengali chat, coupon, COD + Card + UPI orders, history, reviews, related) | 26 | all passed |

Highlights confirmed in the runs: 20 products seeded, midnight stock 14 on a fresh DB, gift search returns `aurelia-classic`, `meridian-chrono`, `minimal-steel`; `add the second one` adds Meridian (₹4,799); `wishlist it` saves Meridian and syncs all its cards; Bengali `দাম কত?` answers the Meridian price; `TIMELESS10` gives −₹480 → ₹4,319; COD order `WV-1001` confirms, clears the bag and is listed with its item snapshot; Card order gets `TXN-CARD-…` / `Paid (simulated)`; history persists across reload and is isolated per session.

---

## Notes & limitations

- Payments, refunds, EMI and order tracking are **simulated** demo behaviour — there is no payment gateway integration.
- The account modal and newsletter store data in `localStorage` only.
- Local mode uses a single SQLite file with uvicorn's default single process; Docker runs a single uvicorn worker against PostgreSQL.
- Ollama adds natural phrasing but is never required for any feature; with Ollama offline the first star/gift replies use deterministic templates.
- GitHub-style `watchverse.db`, `.env`, logs and caches are excluded via `.gitignore` / `.dockerignore`.

---

## License

Released under the [MIT License](LICENSE). You are free to use, modify and share this project, including commercially, with attribution — provided "as is", without warranty.
