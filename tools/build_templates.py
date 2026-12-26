"""Build WatchVerse Jinja templates from the script-stripped Stitch prototype markup.

Run from the repository root:
    python tools/build_templates.py

Source markup lives in tools/prototype_markup (copies of D:\\WatchVerse\\ui page,
with prototype <script> blocks removed). Generated templates go to
backend/app/templates. Never edit the prototypes themselves.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "tools" / "prototype_markup"
OUT = ROOT / "backend" / "app" / "templates"
WATCHES = "/static/images/watches"

IMG_MAP = {
    "hero_sovereign_gold.jpg": "sovereign-gold.jpg",
    "watch_aurelia_classic.jpg": "aurelia-classic.jpg",
    "watch_noir_chronograph.jpg": "noir-chronograph.jpg",
    "watch_heritage_classic.jpg": "heritage-classic.jpg",
    "watch_smart_celestor.jpg": "titan-celestor-smart.jpg",
    "watch_eclat_rosegold.jpg": "eclat-rosegold.jpg",
    "watch_meridian_chrono.jpg": "meridian-chrono.jpg",
    "watch_sovereign_gold.jpg": "sovereign-gold.jpg",
    "watch_omega_seamaster.jpg": "omega-seamaster.jpg",
    "watch_tag_carrera.jpg": "tag-carrera.jpg",
    "pdp_sovereign_main.jpg": "midnight-sovereign.jpg",
    "pdp_sovereign_dial_macro.jpg": "midnight-sovereign-2.jpg",
    "pdp_sovereign_side.jpg": "midnight-sovereign-3.jpg",
    "pdp_sovereign_clasp.jpg": "midnight-sovereign-4.jpg",
}


def read(name: str) -> str:
    return (SRC / name).read_text(encoding="utf-8")


# Store-wide returns policy is 14 days; align prototype copy when generating templates.
POLICY_COPY_FIXES = {
    "7-Day Return Guarantee": "14-Day Return Guarantee",
    "7-Day Easy Returns": "14-Day Easy Returns",
    "7-Day Returns": "14-Day Returns",
}


def write(rel: str, text: str) -> None:
    for old, new in POLICY_COPY_FIXES.items():
        text = text.replace(old, new)
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")
    print(f"  wrote {p.relative_to(ROOT)} ({len(text):,} bytes)")


def between(s: str, start_marker: str, end_marker: str) -> str:
    a = s.index(start_marker)
    b = s.index(end_marker, a)
    return s[a:b]


def must_replace(s: str, old: str, new: str, count: int = 1) -> str:
    found = s.count(old)
    if found != count:
        raise ValueError(f"expected {count} occurrence(s), found {found}: {old[:110]!r}")
    return s.replace(old, new)


def _fix_img(match: re.Match) -> str:
    tag = match.group(0)
    dm = re.search(r'data-stitch-original-src="[^"]*===\.\./\.\./images/([^"]+)"', tag)
    if not dm:
        raise ValueError(f"img without data-stitch source: {tag[:160]!r}")
    fname = dm.group(1)
    if fname not in IMG_MAP:
        raise ValueError(f"unmapped prototype image: {fname}")
    tag = re.sub(r'src="[^"]*"', f'src="{WATCHES}/{IMG_MAP[fname]}"', tag, count=1)
    tag = re.sub(r'\s+data-stitch-original-src="[^"]*"', "", tag)
    return tag


def cleanup(s: str) -> str:
    s = re.sub(r"<img\b[^>]*>", _fix_img, s, flags=re.S)
    s = re.sub(r'\s+data-stitch-vh="[^"]*"', "", s)
    s = re.sub(r'\s+data-stitch-original-src="[^"]*"', "", s)
    s = re.sub(r'(href|src)="\.\./watchverse-home/[^"]*"', r'\1="/"', s)
    s = re.sub(r'(href|src)="\.\./watchverse-collection/[^"]*"', r'\1="/watches"', s)
    s = re.sub(r'(href|src)="\.\./watchverse-checkout/[^"]*"', r'\1="/checkout"', s)
    s = re.sub(r'(href|src)="\.\./watchverse-wishlist/[^"]*"', r'\1="/wishlist"', s)
    s = re.sub(r'(href|src)="\.\./watchverse-product/[^"]*"', r'\1="/watches"', s)
    if "../watchverse-" in s:
        raise ValueError("unrewritten prototype link remains")
    s = s.replace("<!--INLINE_SCRIPT_REMOVED-->", "")
    return s


def dedupe_ids(s: str) -> str:
    seen: set[str] = set()

    def repl(m: re.Match) -> str:
        i = m.group(1)
        if i in seen:
            print(f"    (dropped duplicate id={i})")
            return ""
        seen.add(i)
        return m.group(0)

    return re.sub(r'\sid="([^"]+)"', repl, s)


# ---------------------------------------------------------------------------
# Partials (canonical shared widgets built from the home prototype)
# ---------------------------------------------------------------------------
def build_partials() -> dict[str, str]:
    home = read("home.html")
    partials: dict[str, str] = {}

    # Head assets: config + base style from the prototype, with the Tailwind browser build and
    # Google Fonts served from local vendored copies so the app works offline.
    head = home[home.index("<head>") + len("<head>"): home.index("</head>")]
    head = re.sub(r"\s*<title>.*?</title>", "", head, flags=re.S)
    head = head.replace(' data-stitch-original-src="f62c1e7e9b37b87b===../../tailwind.config.js"', "")
    head = must_replace(
        head,
        '<script src="https://cdn.tailwindcss.com?plugins=forms,container-queries"></script>',
        '<script src="/static/vendor/tailwindcss.js"></script>',
    )
    font_links = [
        ('<link href="https://fonts.googleapis.com/css2?family=Playfair:wght@600&amp;display=swap" rel="stylesheet">',
         '<link rel="stylesheet" href="/static/vendor/fonts/playfair.css">'),
        ('<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@400;600&amp;display=swap" rel="stylesheet">',
         '<link rel="stylesheet" href="/static/vendor/fonts/poppins.css">'),
        ('<link href="https://fonts.googleapis.com/css2?family=Source+Code+Pro:wght@500&amp;display=swap" rel="stylesheet">',
         '<link rel="stylesheet" href="/static/vendor/fonts/source-code-pro.css">'),
        ('<link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&amp;display=block" rel="stylesheet">',
         '<link rel="stylesheet" href="/static/vendor/fonts/material-symbols.css">'),
    ]
    for old, new in font_links:
        head = must_replace(head, old, new)
    if "{{" in head or "{%" in head:
        raise ValueError("head assets contain Jinja delimiters")
    if "https://" in head:
        raise ValueError("head assets still reference remote URLs")
    partials["partials/head_assets.html"] = head.strip("\n") + "\n"

    # --- AI widget --------------------------------------------------------
    ai = cleanup(between(
        home,
        "<!-- Floating WatchVerse AI Concierge Button (when drawer is minimized/closed) -->",
        "<!-- Slide-over Cart Drawer -->",
    ))
    # Both FAB and drawer start hidden; app.js decides based on boot.page.
    ai = must_replace(
        ai,
        'id="ai-drawer" aria-label="WatchVerse AI Assistant" class="fixed bottom-4 right-4 z-40 w-[380px] sm:w-[420px] max-w-[calc(100vw-2rem)] bg-surface border border-accent-gold rounded-lg shadow-2xl flex flex-col overflow-hidden"',
        'id="ai-drawer" aria-label="WatchVerse AI Assistant" class="fixed bottom-4 right-4 z-40 w-[380px] sm:w-[420px] max-w-[calc(100vw-2rem)] bg-surface border border-accent-gold rounded-lg shadow-2xl flex flex-col overflow-hidden" hidden',
    )
    # Empty the messages feed (history is rendered by app.js).
    m_start = ai.index('<div id="ai-messages"')
    m_open_end = ai.index(">", m_start) + 1
    chips_comment = ai.index("<!-- AI Quick Action Chips -->")
    ai = ai[:m_open_end] + "\n      </div>\n\n      " + ai[chips_comment:]
    # Static quick chips row.
    chips_start = ai.index("<!-- AI Quick Action Chips -->")
    chips_end = ai.index("<!-- AI Chat Input -->")
    chip_cls = ("px-2.5 py-1 rounded-full bg-surface-container border border-outline-variant "
                "font-label text-label-sm text-on-surface hover:border-primary transition-colors duration-state-change")
    new_chips = f'''<!-- AI Quick Action Chips -->
      <div id="ai-chips" class="px-gutter-md py-2 bg-surface border-t border-outline-variant flex flex-wrap gap-1.5">
        <button type="button" data-ai-chip="Show watches under ₹5,000" class="{chip_cls}">Under ₹5,000</button>
        <button type="button" data-ai-chip="Best gold watches" class="{chip_cls}">Gold watches</button>
        <button type="button" data-ai-chip="Show watches for women" class="{chip_cls}">For women</button>
        <button type="button" data-ai-chip="Track my order" class="{chip_cls}">Track order</button>
      </div>

      '''
    ai = ai.replace('class="flex-1 rounded-full border border-outline', 'class="flex-1 min-w-0 rounded-full border border-outline')
    ai = ai[:chips_start] + new_chips + ai[chips_end:]
    partials["partials/ai_widget.html"] = "<!-- WatchVerse AI Assistant (canonical) -->\n" + ai.strip("\n") + "\n"

    # --- Cart drawer --------------------------------------------------------
    cart = cleanup(between(home, "<!-- Slide-over Cart Drawer -->", "<!-- Slide-over Wishlist Drawer -->"))
    cart = must_replace(
        cart,
        '''            <button type="button" id="apply-coupon-btn" class="px-4 py-2 rounded-sm border border-primary text-primary font-label text-label-lg hover:bg-primary hover:text-on-primary transition-colors duration-state-change">Apply</button>
          </div>
          <div class="flex items-center justify-between font-title text-title-md text-primary">
            <span>Subtotal</span>
            <span id="cart-subtotal" class="tabular-nums">₹0</span>
          </div>''',
        '''            <button type="button" id="apply-coupon-btn" class="px-4 py-2 rounded-sm border border-primary text-primary font-label text-label-lg hover:bg-primary hover:text-on-primary transition-colors duration-state-change">Apply</button>
          </div>
          <p id="cart-coupon-msg" class="font-body text-label-sm text-on-surface-variant" hidden></p>
          <div id="cart-drawer-discount-row" class="flex items-center justify-between font-body text-body-md text-success" hidden>
            <span>Coupon Discount</span>
            <span id="cart-drawer-discount" class="tabular-nums">-₹0</span>
          </div>
          <div class="flex items-center justify-between font-title text-title-md text-primary">
            <span>Subtotal</span>
            <span id="cart-subtotal" class="tabular-nums">₹0</span>
          </div>''',
    )
    cart = must_replace(
        cart,
        '''          <div class="flex items-center justify-between font-title text-title-md text-primary">
            <span>Subtotal</span>
            <span id="cart-subtotal" class="tabular-nums">₹0</span>
          </div>''',
        '''          <div class="flex items-center justify-between font-title text-title-md text-primary">
            <span id="cart-drawer-total-label">Subtotal</span>
            <span id="cart-subtotal" class="tabular-nums">₹0</span>
          </div>''',
    )
    partials["partials/cart_drawer.html"] = cart.strip("\n") + "\n"

    # --- Wishlist drawer ----------------------------------------------------
    wd = cleanup(between(home, "<!-- Slide-over Wishlist Drawer -->", "<!-- Quick View / Product Detail Modal -->"))
    partials["partials/wishlist_drawer.html"] = wd.strip("\n") + "\n"

    # --- Quick view ---------------------------------------------------------
    qv = cleanup(between(home, "<!-- Quick View / Product Detail Modal -->", "<!-- Account & Track Order Modal -->"))
    qv = must_replace(
        qv,
        '''            <div class="flex items-center justify-between gap-2">
              <span id="qv-badge" class="px-2.5 py-0.5 rounded-sm bg-primary text-on-primary font-label text-label-sm uppercase">BESTSELLER</span>
              <button type="button" id="close-qv-btn"''',
        '''            <div class="flex items-center justify-between gap-2">
              <div class="flex items-center gap-2 min-w-0">
                <span id="qv-brand" class="font-label text-label-sm text-secondary uppercase tracking-wider"></span>
                <span id="qv-badge" class="px-2.5 py-0.5 rounded-sm bg-primary text-on-primary font-label text-label-sm uppercase">BESTSELLER</span>
              </div>
              <button type="button" id="close-qv-btn"''',
    )
    qv = must_replace(
        qv,
        '''<button type="button" id="qv-wishlist-btn" aria-label="Add to wishlist" class="w-11 h-11 rounded-sm border border-outline flex items-center justify-center hover:bg-surface-container">
              <span class="material-symbols-outlined">favorite</span>
            </button>''',
        '''<button type="button" id="qv-wishlist-btn" aria-label="Add to wishlist" class="w-11 h-11 rounded-sm border border-outline flex items-center justify-center hover:bg-surface-container">
              <span id="qv-wishlist-icon" class="material-symbols-outlined">favorite_border</span>
            </button>''',
    )
    partials["partials/quickview.html"] = qv.strip("\n") + "\n"

    # --- Account modal ------------------------------------------------------
    acc = cleanup(between(home, "<!-- Account & Track Order Modal -->", "<!-- Toast Notification -->"))
    acc = must_replace(
        acc,
        '''        </form>
      </div>
    </div>''',
        '''        </form>
        <button type="button" id="account-signout-btn" class="w-full mt-3 py-2 rounded-sm border border-outline text-on-surface-variant font-label text-label-sm hover:border-primary hidden">Sign Out</button>
      </div>
    </div>''',
    )
    partials["partials/account_modal.html"] = acc.strip("\n") + "\n"

    # --- Toast --------------------------------------------------------------
    toast = cleanup(between(home, "<!-- Toast Notification -->", "\n\n  </div>\n\n  <!--INLINE_SCRIPT_REMOVED-->"))
    partials["partials/toast.html"] = toast.strip("\n") + "\n"

    for rel, text in partials.items():
        write(rel, text)
    return partials


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
def build_home() -> None:
    home = read("home.html")
    inner = cleanup(between(home, '  <div class="min-h-[1024px] flex flex-col" data-stitch-vh', "</footer>") + "</footer>")
    inner = "  " + inner.strip()
    html = f'''{{% extends "base.html" %}}
{{% block title %}}WatchVerse — Timeless Watches &amp; AI Horology Concierge{{% endblock %}}
{{% block content %}}
{inner}

    {{% include "partials/ai_widget.html" %}}
    {{% include "partials/cart_drawer.html" %}}
    {{% include "partials/wishlist_drawer.html" %}}
    {{% include "partials/quickview.html" %}}
    {{% include "partials/account_modal.html" %}}
    {{% include "partials/toast.html" %}}
  </div>
{{% endblock %}}
{{% block scripts %}}
<script src="/static/js/home.js"></script>
{{% endblock %}}
'''
    write("home.html", dedupe_ids(html))


def build_collection() -> None:
    col = read("all collection.html")
    inner = cleanup(between(
        col,
        '  <div class="min-h-[1024px] flex flex-col pb-24" data-stitch-vh',
        "<!-- Floating WatchVerse AI Button (when minimized) -->",
    ).rstrip())
    inner = "  " + inner.strip()

    # Brand filter group: rendered dynamically with facet counts.
    b_start = inner.index("<!-- Brand Filter Group -->")
    p_start = inner.index("<!-- Price Filter Group -->")
    inner = inner[:b_start] + '''<!-- Brand Filter Group -->
            <details open class="border-b border-outline-variant pb-3">
              <summary class="flex items-center justify-between cursor-pointer font-title text-title-md text-primary list-none">
                <span>Brand</span>
                <span class="material-symbols-outlined text-title-md text-on-surface-variant">expand_less</span>
              </summary>
              <div class="mt-3 flex flex-col gap-2 font-body text-body-md" id="brand-filter-list"></div>
            </details>

            ''' + inner[p_start:]

    # Price filter group: checkbox list rendered dynamically; slider stays static.
    p_start = inner.index("<!-- Price Filter Group -->")
    o_start = inner.index("<!-- Occasion Filter Group -->")
    inner = inner[:p_start] + '''<!-- Price Filter Group -->
            <details open class="border-b border-outline-variant pb-3">
              <summary class="flex items-center justify-between cursor-pointer font-title text-title-md text-primary list-none">
                <span>Price</span>
                <span class="material-symbols-outlined text-title-md text-on-surface-variant">expand_less</span>
              </summary>
              <div class="mt-3 flex flex-col gap-2 font-body text-body-md">
                <div id="price-filter-list" class="flex flex-col gap-2"></div>
                <div class="pt-2">
                  <input id="max-price-slider" type="range" min="5000" max="400000" step="5000" value="400000" class="w-full accent-primary cursor-pointer">
                  <div class="flex items-center justify-between font-mono text-mono-sm text-on-surface-variant mt-1 tabular-nums">
                    <span>₹5,000</span>
                    <span id="slider-max-label">Up to ₹4,00,000</span>
                  </div>
                </div>
              </div>
            </details>

            ''' + inner[o_start:]

    inner = must_replace(
        inner,
        '''<option value="discount">Highest Discount</option>''',
        '''<option value="discount">Highest Discount</option>
                  <option value="newest">Newest Arrivals</option>''',
    )
    inner = must_replace(
        inner,
        '''<span>Show All 14 Watches</span>''',
        '''<span id="load-more-label">Show All Watches</span>''',
    )
    # Pagination: page buttons are rendered by watches.js; keep only next-page button.
    inner = re.sub(
        r'<div class="flex items-center gap-1\.5" id="pagination-controls">.*?</div>',
        '''<div class="flex items-center gap-1.5" id="pagination-controls">
              <button type="button" id="next-page-btn" aria-label="Next page" class="w-9 h-9 rounded-full border border-outline-variant bg-surface-card text-on-surface hover:border-primary flex items-center justify-center">
                <span class="material-symbols-outlined text-title-md">chevron_right</span>
              </button>
            </div>''',
        inner,
        count=1,
        flags=re.S,
    )
    if 'data-page="1"' in inner:
        raise ValueError("collection pagination still has static page buttons")

    html = f'''{{% extends "base.html" %}}
{{% block title %}}All Watches &amp; Collections — WatchVerse{{% endblock %}}
{{% block content %}}
{inner}

    {{% include "partials/ai_widget.html" %}}
    {{% include "partials/cart_drawer.html" %}}
    {{% include "partials/wishlist_drawer.html" %}}
    {{% include "partials/quickview.html" %}}
    {{% include "partials/account_modal.html" %}}
    {{% include "partials/toast.html" %}}
  </div>
{{% endblock %}}
{{% block scripts %}}
<script src="/static/js/watches.js"></script>
{{% endblock %}}
'''
    write("collection.html", dedupe_ids(html))


def build_product() -> None:
    pdp = read("product detail.html")
    inner = cleanup(between(
        pdp,
        '  <div class="min-h-[1024px] flex flex-col pb-24" data-stitch-vh',
        "<!-- Toast Notification -->",
    ).rstrip())
    inner = "  " + inner.strip()

    util_start = pdp.index("<!-- 360 / Video / Zoom / EMI / Buy Now Modal -->")
    util_end = pdp.index("<!-- Bottom-Right WatchVerse AI Bot -->")
    utility = cleanup(pdp[util_start:util_end]).strip()

    # --- Targeted hydration hooks -----------------------------------------
    inner = must_replace(
        inner,
        '''<a href="/watches" class="hover:text-primary transition-colors duration-state-change">Men</a>''',
        '''<a id="breadcrumb-gender" href="/watches?gender=Men" class="hover:text-primary transition-colors duration-state-change">Men</a>''',
    )
    inner = must_replace(
        inner,
        '''<a href="/watches" class="hover:text-primary transition-colors duration-state-change">Automatic</a>''',
        '''<a id="breadcrumb-cat" href="/watches?category=Automatic" class="hover:text-primary transition-colors duration-state-change">Automatic</a>''',
    )
    inner = must_replace(
        inner,
        '''<div class="flex items-center gap-0.5 text-accent-gold" aria-label="4.8 out of 5 stars">''',
        '''<div id="product-stars" class="flex items-center gap-0.5 text-accent-gold" aria-label="4.8 out of 5 stars">''',
    )
    inner = must_replace(
        inner,
        '''<strong class="font-semibold tabular-nums">₹3,583/month</strong>''',
        '''<strong id="emi-amount" class="font-semibold tabular-nums">₹3,583/month</strong>''',
    )
    inner = must_replace(
        inner,
        '''value="110001" placeholder="Enter pincode"''',
        '''value="" placeholder="Enter pincode"''',
    )
    inner = must_replace(
        inner,
        '''<p id="pincode-result" class="flex items-center gap-1.5 font-body text-body-md text-success">''',
        '''<p id="pincode-result" class="flex items-center gap-1.5 font-body text-body-md text-success" hidden>''',
    )
    inner = must_replace(
        inner,
        '''<button type="button" role="tab" aria-selected="false" data-tab="reviews" class="pdp-tab pb-2 border-b-2 border-transparent font-label text-label-lg text-on-surface-variant hover:text-primary transition-colors">Reviews (324)</button>''',
        '''<button type="button" role="tab" aria-selected="false" data-tab="reviews" id="tab-reviews-btn" class="pdp-tab pb-2 border-b-2 border-transparent font-label text-label-lg text-on-surface-variant hover:text-primary transition-colors">Reviews</button>''',
    )
    inner = must_replace(
        inner,
        '''<ul class="grid grid-cols-1 sm:grid-cols-2 gap-gutter-sm pt-2">
                <li class="flex items-start gap-2 font-body text-body-md text-on-surface">''',
        '''<ul id="product-highlights" class="grid grid-cols-1 sm:grid-cols-2 gap-gutter-sm pt-2">
                <li class="flex items-start gap-2 font-body text-body-md text-on-surface">''',
    )
    # Specs tab -> empty container hydrated by product.js.
    spec_start = inner.index("<!-- Specifications Tab -->")
    spec_end = inner.index("<!-- Reviews Tab -->")
    inner = inner[:spec_start] + '''<!-- Specifications Tab -->
          <div id="tab-panel-specifications" class="tab-panel" hidden>
            <div id="specs-grid" class="grid grid-cols-1 md:grid-cols-2 gap-gutter-lg bg-surface-card border border-outline-variant rounded-md p-gutter-lg"></div>
          </div>

          ''' + inner[spec_end:]

    # Reviews summary ids + rating select + empty list (hydrated by product.js).
    inner = must_replace(
        inner,
        '''<span class="font-display text-display-xl text-primary tabular-nums">4.8</span>''',
        '''<span id="reviews-avg" class="font-display text-display-xl text-primary tabular-nums">4.8</span>''',
    )
    inner = must_replace(
        inner,
        '''<div class="flex items-center text-accent-gold">
                      <span class="material-symbols-outlined text-title-md" style="font-variation-settings:&#39;FILL&#39; 1">star</span>''',
        '''<div id="reviews-stars" class="flex items-center text-accent-gold">
                      <span class="material-symbols-outlined text-title-md" style="font-variation-settings:&#39;FILL&#39; 1">star</span>''',
    )
    inner = must_replace(
        inner,
        '''<p class="font-body text-body-md text-on-surface-variant">Based on 324 verified reviews</p>''',
        '''<p id="reviews-count-label" class="font-body text-body-md text-on-surface-variant">Based on 0 verified reviews</p>''',
    )
    inner = must_replace(
        inner,
        '''<span class="font-label text-label-lg text-primary">Write a Review</span>
                  <input id="review-author" type="text" required placeholder="Your name"''',
        '''<span class="font-label text-label-lg text-primary">Write a Review</span>
                  <select id="review-rating" aria-label="Your rating" class="w-full min-w-0 rounded-sm border border-outline bg-surface-container-low px-3 py-2 font-body text-body-md">
                    <option value="5">★★★★★ — Excellent</option>
                    <option value="4">★★★★ — Very Good</option>
                    <option value="3">★★★ — Good</option>
                    <option value="2">★★ — Fair</option>
                    <option value="1">★ — Poor</option>
                  </select>
                  <input id="review-author" type="text" required placeholder="Your name"''',
    )
    # Replace static reviews list content with empty container.
    inner = re.sub(
        r'(<div id="reviews-list" class="lg:col-span-8 flex flex-col gap-gutter-md">).*?(</div>\s*</div>\s*</div>\s*<!-- Warranty Tab -->)',
        r'\1\n              </div>\n            </div>\n          </div>\n\n          ' + "<!-- Warranty Tab -->",
        inner,
        count=1,
        flags=re.S,
    )

    html = f'''{{% extends "base.html" %}}
{{% block title %}}{{{{ product.name }}}} — WatchVerse{{% endblock %}}
{{% block content %}}
{inner}

    {{% include "partials/ai_widget.html" %}}
    {{% include "partials/cart_drawer.html" %}}
    {{% include "partials/wishlist_drawer.html" %}}
    {{% include "partials/quickview.html" %}}
    {{% include "partials/account_modal.html" %}}
    {utility}
    {{% include "partials/toast.html" %}}
  </div>
{{% endblock %}}
{{% block scripts %}}
<script src="/static/js/product.js"></script>
{{% endblock %}}
'''
    write("product.html", dedupe_ids(html))


def _profile_patches(inner: str) -> str:
    """Make header + sidebar profile text dynamic (checkout.hmtl / wishlist.html)."""
    inner = must_replace(
        inner,
        '''<span class="w-6 h-6 rounded-full bg-secondary-container text-on-secondary-container font-label text-label-sm flex items-center justify-center">S</span>
            <span class="font-label text-label-lg text-primary" data-design-text-token="label-lg">Supriyo</span>''',
        '''<span id="profile-avatar" class="w-6 h-6 rounded-full bg-secondary-container text-on-secondary-container font-label text-label-sm flex items-center justify-center">A</span>
            <span id="profile-name" class="font-label text-label-lg text-primary" data-design-text-token="label-lg">Account</span>''',
    )
    inner = must_replace(
        inner,
        '''<div class="w-16 h-16 rounded-full bg-dark-banner text-accent-gold-light font-headline text-headline-lg flex items-center justify-center border-2 border-accent-gold">SK</div>''',
        '''<div id="profile-avatar-lg" class="w-16 h-16 rounded-full bg-dark-banner text-accent-gold-light font-headline text-headline-lg flex items-center justify-center border-2 border-accent-gold">WV</div>''',
    )
    inner = must_replace(
        inner,
        '''<p class="font-headline text-headline-md text-primary" data-design-text-token="headline-md">Supriyo Kanrar</p>
                <p class="font-body text-body-md text-on-surface-variant">collector@watchverse.in</p>''',
        '''<p id="profile-fullname" class="font-headline text-headline-md text-primary" data-design-text-token="headline-md">Guest Collector</p>
                <p id="profile-email" class="font-body text-body-md text-on-surface-variant">Sign in to sync your profile</p>''',
    )
    return inner


def build_checkout() -> None:
    chk = read("checkout.html")
    body = between(
        chk,
        '  <div class="min-h-[1024px] flex flex-col pb-24" data-stitch-vh',
        "</footer>",
    ) + "</footer>"
    inner = cleanup(body).rstrip()
    inner = "  " + inner.strip()
    inner = _profile_patches(inner)

    # Remove hardcoded demo values; checkout.js prefills from profile/AI checkout data.
    for old, new in [
        ('id="cust-name" type="text" required value="Supriyo Kanrar"', 'id="cust-name" type="text" required value="" autocomplete="name" placeholder="Your full name"'),
        ('id="cust-phone" type="tel" required value="+91 98300 45120"', 'id="cust-phone" type="tel" required value="" autocomplete="tel" placeholder="10-digit mobile number"'),
        ('id="cust-address" type="text" required value="House 42, Park Street, Kolkata"', 'id="cust-address" type="text" required value="" autocomplete="street-address" placeholder="House / flat, street, area"'),
        ('id="cust-city" type="text" required value="Kolkata"', 'id="cust-city" type="text" required value="" autocomplete="address-level2" placeholder="City"'),
        ('id="cust-pincode" type="text" maxlength="6" required value="700016"', 'id="cust-pincode" type="text" maxlength="6" required value="" inputmode="numeric" placeholder="6-digit pincode"'),
    ]:
        inner = must_replace(inner, old, new)

    # Cart summary: discount row + coupon input block.
    inner = must_replace(
        inner,
        '''            <div class="flex items-center justify-between">
              <dt class="text-on-surface-variant">Estimated Tax</dt>
              <dd class="font-label text-label-lg text-primary tabular-nums">₹0</dd>
            </div>
            <div class="flex items-center justify-between pt-3 border-t border-outline-variant">''',
        '''            <div class="flex items-center justify-between">
              <dt class="text-on-surface-variant">Estimated Tax</dt>
              <dd class="font-label text-label-lg text-primary tabular-nums">₹0</dd>
            </div>
            <div id="cart-sum-discount-row" class="flex items-center justify-between text-success" hidden>
              <dt class="text-success">Coupon Discount <span id="cart-sum-coupon" class="font-mono text-mono-sm"></span></dt>
              <dd id="cart-sum-discount" class="font-label text-label-lg tabular-nums">-₹0</dd>
            </div>
            <div class="flex items-center justify-between pt-3 border-t border-outline-variant">''',
    )
    inner = must_replace(
        inner,
        '''          <button type="button" id="proceed-checkout-btn" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" class="w-full inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-secondary transition-colors duration-state-change">''',
        '''          <div class="flex flex-col gap-1.5">
            <div class="flex gap-2">
              <input id="cart-page-coupon-input" type="text" placeholder="Promo code (try VERSE10)" aria-label="Promo code" class="flex-1 min-w-0 rounded-sm border border-outline bg-surface-container-low px-3 py-2 font-mono text-mono-sm text-on-surface">
              <button type="button" id="cart-page-apply-coupon-btn" class="px-4 py-2 rounded-sm border border-primary text-primary font-label text-label-lg hover:bg-primary hover:text-on-primary transition-colors duration-state-change">Apply</button>
            </div>
            <p id="cart-page-coupon-msg" class="font-body text-label-sm text-on-surface-variant" hidden></p>
          </div>

          <button type="button" id="proceed-checkout-btn" data-component-id="button-primary" data-component-type="button" data-component-variant="primary" class="w-full inline-flex items-center justify-center gap-2 px-6 py-3.5 rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-secondary transition-colors duration-state-change">''',
    )

    # Checkout summary: discount row.
    inner = must_replace(
        inner,
        '''              <div class="flex items-center justify-between">
                <dt class="text-on-surface-variant">Delivery</dt>
                <dd class="font-label text-label-lg text-success">FREE</dd>
              </div>
              <div class="flex items-center justify-between pt-2 border-t border-outline-variant">''',
        '''              <div class="flex items-center justify-between">
                <dt class="text-on-surface-variant">Delivery</dt>
                <dd class="font-label text-label-lg text-success">FREE</dd>
              </div>
              <div id="chk-discount-row" class="flex items-center justify-between text-success" hidden>
                <dt class="text-success">Coupon Discount <span id="chk-coupon" class="font-mono text-mono-sm"></span></dt>
                <dd id="chk-discount" class="font-label text-label-lg tabular-nums">-₹0</dd>
              </div>
              <div class="flex items-center justify-between pt-2 border-t border-outline-variant">''',
    )

    # Success modal extracted from the prototype.
    modal = cleanup(between(chk, '<div id="order-success-modal"', "<!-- Toast -->")).rstrip()
    modal = must_replace(
        modal,
        '''<p><strong class="font-label text-primary">Estimated Delivery:</strong> <span>Within 48 hours</span></p>''',
        '''<p><strong class="font-label text-primary">Estimated Delivery:</strong> <span id="modal-eta">2–4 business days</span></p>''',
    )
    modal = must_replace(
        modal,
        '''<p><strong class="font-label text-primary">Estimated Delivery:</strong> <span id="modal-eta">2–4 business days</span></p>''',
        '''<p><strong class="font-label text-primary">Estimated Delivery:</strong> <span id="modal-eta">2–4 business days</span></p>
        <p><strong class="font-label text-primary">Deliver To:</strong> <span id="modal-address" class="text-on-surface-variant"></span></p>''',
    )

    html = f'''{{% extends "base.html" %}}
{{% block title %}}Shopping Bag &amp; Checkout — WatchVerse{{% endblock %}}
{{% block content %}}
{inner}

    {{% include "partials/account_modal.html" %}}
    {{% include "partials/ai_widget.html" %}}
    {{% include "partials/toast.html" %}}
  </div>

  <!-- Order Success Modal -->
  {modal}
{{% endblock %}}
{{% block scripts %}}
<script src="/static/js/checkout.js"></script>
{{% endblock %}}
'''
    write("checkout.html", dedupe_ids(html))


def build_wishlist() -> None:
    wl = read("wishlist.html")
    body = between(
        wl,
        '  <div class="min-h-[1024px] flex flex-col pb-24" data-stitch-vh',
        "</footer>",
    ) + "</footer>"
    inner = cleanup(body).rstrip()
    inner = "  " + inner.strip()
    inner = _profile_patches(inner)

    html = f'''{{% extends "base.html" %}}
{{% block title %}}My Wishlist — WatchVerse{{% endblock %}}
{{% block content %}}
{inner}

    {{% include "partials/account_modal.html" %}}
    {{% include "partials/ai_widget.html" %}}
    {{% include "partials/toast.html" %}}
  </div>
{{% endblock %}}
{{% block scripts %}}
<script src="/static/js/wishlist.js"></script>
{{% endblock %}}
'''
    write("wishlist.html", dedupe_ids(html))


def build_404() -> None:
    html = '''{% extends "base.html" %}
{% block title %}Page Not Found — WatchVerse{% endblock %}
{% block content %}
  <div class="min-h-screen flex flex-col">
    <header class="sticky top-0 z-30 bg-surface border-b border-outline-variant">
      <div class="max-w-7xl mx-auto px-gutter-md lg:px-page-margin py-3.5 flex items-center justify-between gap-gutter-md">
        <a href="/" class="flex items-center gap-2.5 group rounded-sm">
          <svg width="36" height="36" viewBox="0 0 36 36" fill="none" aria-hidden="true" class="shrink-0">
            <rect width="36" height="36" rx="8" fill="#181614"></rect>
            <path d="M9 11L13.5 24L18 14L22.5 24L27 11" stroke="#C59B4A" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"></path>
            <circle cx="18" cy="8.5" r="1.5" fill="#EDC06B"></circle>
          </svg>
          <span class="font-headline text-headline-md tracking-wide text-primary leading-none">WATCHVERSE</span>
        </a>
        <nav class="flex items-center gap-4 font-label text-label-lg">
          <a href="/" class="hover:text-secondary transition-colors">Home</a>
          <a href="/watches" class="hover:text-secondary transition-colors">Watches</a>
          <a href="/wishlist" class="hover:text-secondary transition-colors">Wishlist</a>
          <a href="/checkout" class="hover:text-secondary transition-colors">Cart</a>
        </nav>
      </div>
    </header>
    <main class="flex-1 flex items-center justify-center px-gutter-md py-section bg-surface-container-low">
      <div class="max-w-xl w-full text-center bg-surface-card border border-outline-variant rounded-lg p-gutter-xl shadow-sm">
        <span class="material-symbols-outlined text-display-xl text-secondary" aria-hidden="true">watch_off</span>
        <p class="font-label text-label-sm text-secondary uppercase tracking-widest mt-3">Error 404</p>
        <h1 class="font-display text-display-lg text-primary mt-1">This timepiece slipped out of time</h1>
        <p class="font-body text-body-lg text-on-surface-variant mt-3">
          The page you are looking for doesn’t exist or may have been moved. Explore our curated collection or ask WatchVerse AI for help finding the right watch.
        </p>
        <div class="flex flex-wrap items-center justify-center gap-gutter-md mt-6">
          <a href="/" class="inline-flex items-center gap-2 px-gutter-lg py-3 rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-on-surface-variant transition-colors">
            <span class="material-symbols-outlined text-title-md" aria-hidden="true">home</span>
            <span>Back to Home</span>
          </a>
          <a href="/watches" class="inline-flex items-center gap-2 px-gutter-lg py-3 rounded-sm border border-primary text-primary font-label text-label-lg hover:bg-surface-container-high transition-colors">
            <span>Browse Watches</span>
            <span class="material-symbols-outlined text-title-md" aria-hidden="true">arrow_forward</span>
          </a>
          <button type="button" data-open-ai class="inline-flex items-center gap-2 px-gutter-lg py-3 rounded-sm bg-secondary-container text-on-secondary-container border border-accent-gold font-label text-label-lg hover:bg-surface-container-high transition-colors">
            <span class="material-symbols-outlined text-title-md" aria-hidden="true">auto_awesome</span>
            <span>Ask WatchVerse AI</span>
          </button>
        </div>
      </div>
    </main>
    {% include "partials/ai_widget.html" %}
    {% include "partials/cart_drawer.html" %}
    {% include "partials/account_modal.html" %}
    {% include "partials/toast.html" %}
  </div>
{% endblock %}
{% block scripts %}
<script src="/static/js/home.js"></script>
{% endblock %}
'''
    write("404.html", html)


def build_base() -> None:
    base = '''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{% block title %}WatchVerse — Timeless Watches &amp; AI Horology Concierge{% endblock %}</title>
  <link rel="icon" type="image/svg+xml" href="/static/favicon.svg">
  {% include "partials/head_assets.html" %}
  <link rel="stylesheet" href="/static/css/app.css">
  {% block head_extra %}{% endblock %}
</head>
<body class="bg-surface text-on-surface font-body antialiased selection:bg-secondary-container selection:text-on-secondary-container">
{% block content %}{% endblock %}
<script>window.WV_BOOT = {{ boot|tojson }};</script>
<script src="/static/js/app.js"></script>
{% block scripts %}{% endblock %}
</body>
</html>
'''
    write("base.html", base)


def main() -> None:
    print("Building WatchVerse templates ...")
    build_base()
    build_partials()
    build_home()
    build_collection()
    build_product()
    build_checkout()
    build_wishlist()
    build_404()
    print("Done.")


if __name__ == "__main__":
    main()
