/* WatchVerse shared front-end runtime: session, API, cart, wishlist, AI widget. */
(function () {
  "use strict";

  var boot = window.WV_BOOT || { page: "home" };
  var SESSION_KEY = "watchverse_session_id";
  var PROFILE_KEY = "watchverse_profile";
  var SESSION_RE = /^[A-Za-z0-9_-]{8,64}$/;

  // -------------------------------------------------------------------------
  // Tiny helpers
  // -------------------------------------------------------------------------
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(v) {
    return String(v == null ? "" : v)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function formatINR(n) {
    var num = Number(n || 0);
    return "₹" + num.toLocaleString("en-IN");
  }
  function icon(name, cls) {
    return '<span class="material-symbols-outlined ' + (cls || "text-title-md") + '" aria-hidden="true">' + esc(name) + "</span>";
  }
  function setText(sel, text) {
    $$(sel).forEach(function (el) { el.textContent = text; });
  }
  function show(el) { if (el) el.hidden = false; }
  function hide(el) { if (el) el.hidden = true; }

  // -------------------------------------------------------------------------
  // Events
  // -------------------------------------------------------------------------
  var listeners = {};
  function on(evt, fn) {
    (listeners[evt] = listeners[evt] || []).push(fn);
    return function () { off(evt, fn); };
  }
  function off(evt, fn) {
    var arr = listeners[evt] || [];
    var i = arr.indexOf(fn);
    if (i >= 0) arr.splice(i, 1);
  }
  function emit(evt, detail) {
    (listeners[evt] || []).slice().forEach(function (fn) {
      try { fn(detail); } catch (err) { console.error("[WV event " + evt + "]", err); }
    });
  }

  // -------------------------------------------------------------------------
  // Session + API
  // -------------------------------------------------------------------------
  function genSessionId() {
    try {
      var c = window.crypto || window.msCrypto;
      if (c && c.getRandomValues) {
        var a = new Uint8Array(16);
        c.getRandomValues(a);
        return Array.prototype.map.call(a, function (b) { return ("0" + b.toString(16)).slice(-2); }).join("");
      }
    } catch (e) { /* fall through */ }
    return "wv" + Date.now().toString(36) + Math.random().toString(36).slice(2, 12) + Math.random().toString(36).slice(2, 6);
  }
  function getSessionId() {
    var sid = null;
    try { sid = localStorage.getItem(SESSION_KEY); } catch (e) { /* storage blocked */ }
    if (!sid || !SESSION_RE.test(sid)) {
      sid = genSessionId();
      try { localStorage.setItem(SESSION_KEY, sid); } catch (e) { /* ignore */ }
    }
    return sid;
  }
  async function api(path, opts) {
    opts = opts || {};
    var headers = { "Accept": "application/json", "X-Session-Id": getSessionId() };
    var body = opts.body;
    if (body !== undefined && body !== null && typeof body !== "string") {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(body);
    }
    var res;
    try {
      res = await fetch(path, {
        method: (opts.method || "GET").toUpperCase(),
        headers: headers,
        body: body,
        credentials: "same-origin"
      });
    } catch (err) {
      return { ok: false, status: 0, data: { ok: false, message: "Network error — please check your connection and try again." } };
    }
    var data = null;
    try {
      var text = await res.text();
      if (text) { try { data = JSON.parse(text); } catch (e) { data = null; } }
    } catch (e) { data = null; }
    if (data === null || typeof data !== "object") {
      data = { ok: res.ok, message: res.ok ? "" : "Request failed (" + res.status + ")" };
    }
    return { ok: res.ok && data.ok !== false, status: res.status, data: data };
  }

  // -------------------------------------------------------------------------
  // State
  // -------------------------------------------------------------------------
  var state = {
    cart: null,
    wishlist: null,
    profile: null,
    products: {}
  };

  // -------------------------------------------------------------------------
  // Toast
  // -------------------------------------------------------------------------
  var toastTimer = null;
  function toast(msg) {
    var banner = $("#toast-banner");
    if (!banner) { return; }
    var txt = $("#toast-text");
    if (txt) txt.textContent = msg || "";
    banner.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { banner.hidden = true; }, 3000);
  }

  // -------------------------------------------------------------------------
  // Profile
  // -------------------------------------------------------------------------
  function loadProfile() {
    if (state.profile) return state.profile;
    try {
      var raw = localStorage.getItem(PROFILE_KEY);
      if (raw) {
        var p = JSON.parse(raw);
        if (p && p.name) state.profile = p;
      }
    } catch (e) { /* ignore */ }
    return state.profile;
  }
  function getProfile() {
    var p = loadProfile();
    return p ? { name: p.name || "", email: p.email || "" } : null;
  }
  function saveProfile(p) {
    state.profile = p && p.name ? p : null;
    try {
      if (state.profile) localStorage.setItem(PROFILE_KEY, JSON.stringify(state.profile));
      else localStorage.removeItem(PROFILE_KEY);
    } catch (e) { /* ignore */ }
    applyProfile();
    emit("profile:updated", getProfile());
  }
  function initialsOf(name) {
    var parts = String(name || "").trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }
  function firstNameOf(name) { return (String(name || "").trim().split(/\s+/)[0] || ""); }
  function applyProfile() {
    var p = getProfile();
    var name = p ? p.name : "";
    var email = p ? p.email : "";
    var acctLabel = p ? firstNameOf(name) : "Account";
    setText("#account-btn-label", acctLabel);
    setText("#account-label", acctLabel);
    setText("#profile-avatar", initialsOf(name) || "A");
    setText("#profile-name", name || "Account");
    setText("#profile-avatar-lg", initialsOf(name) || "WV");
    setText("#profile-fullname", name || "Guest Collector");
    setText("#profile-email", email || "Sign in to sync your profile");
  }

  // -------------------------------------------------------------------------
  // Product cache
  // -------------------------------------------------------------------------
  function rememberProduct(p) {
    if (p && p.slug) state.products[p.slug] = p;
    return p;
  }
  function rememberProducts(list) {
    (list || []).forEach(rememberProduct);
  }
  function getProduct(slug) { return slug ? state.products[slug] || null : null; }
  function isSaved(slug) {
    return !!(state.wishlist && state.wishlist.slugs && state.wishlist.slugs.indexOf(slug) !== -1);
  }

  // -------------------------------------------------------------------------
  // Cart
  // -------------------------------------------------------------------------
  function cartCount() { return state.cart ? state.cart.count : 0; }

  function updateBadges() {
    setText("#cart-count", String(cartCount()));
    setText("#nav-cart-badge", String(cartCount()));
    setText("#header-cart-badge", String(cartCount()));
    setText("#sidebar-cart-badge", String(cartCount()));
    var wc = state.wishlist ? state.wishlist.count : 0;
    setText("#wishlist-count", String(wc));
    setText("#nav-wish-badge", String(wc));
    setText("#sidebar-wish-badge", String(wc));
  }

  function setCart(cart) {
    if (!cart) return;
    state.cart = cart;
    updateBadges();
    renderCartDrawer();
    emit("cart:updated", cart);
  }

  function renderCartDrawer() {
    var list = $("#cart-items-list");
    if (!list) return;
    var cart = state.cart || { items: [], count: 0, subtotal: 0, discount: 0, total: 0, coupon: "" };
    if (!cart.items || !cart.items.length) {
      list.innerHTML =
        '<div class="flex flex-col items-center justify-center text-center gap-3 py-10">' +
        '<span class="material-symbols-outlined text-display-lg text-on-surface-variant" aria-hidden="true">shopping_bag</span>' +
        '<p class="font-body text-body-md text-on-surface-variant">Your shopping bag is empty. Explore our collections to add a timepiece.</p>' +
        '<a href="/watches" class="inline-flex items-center gap-1.5 px-gutter-md py-2 rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-on-surface-variant transition-colors">' +
        '<span>Explore Watches</span>' + icon("arrow_forward", "text-title-md") + "</a></div>";
    } else {
      list.innerHTML = cart.items.map(function (it) {
        return '<div class="flex gap-gutter-md pb-gutter-md border-b border-outline-variant last:border-b-0 last:pb-0">' +
          '<a href="/watches/' + encodeURIComponent(it.slug) + '" class="shrink-0">' +
          '<img src="' + esc(it.image) + '" alt="' + esc(it.name) + '" class="w-20 h-20 object-cover rounded-sm bg-surface-card border border-outline-variant"></a>' +
          '<div class="flex-1 min-w-0 flex flex-col gap-1.5">' +
            '<div class="flex items-start justify-between gap-2">' +
              '<div class="min-w-0">' +
                '<p class="font-label text-label-sm text-secondary uppercase tracking-wider">' + esc(it.brand || "") + "</p>" +
                '<a href="/watches/' + encodeURIComponent(it.slug) + '" class="font-title text-title-md text-primary hover:underline block truncate">' + esc(it.name) + "</a>" +
              "</div>" +
              '<button type="button" data-cart-remove="' + esc(it.slug) + '" aria-label="Remove ' + esc(it.name) + '" class="w-8 h-8 rounded-full hover:bg-surface-container flex items-center justify-center text-on-surface-variant hover:text-error shrink-0">' + icon("delete", "text-title-md") + "</button>" +
            "</div>" +
            '<div class="flex items-center justify-between gap-2">' +
              '<div class="inline-flex items-center rounded-sm border border-outline-variant bg-surface-card">' +
                '<button type="button" data-cart-dec="' + esc(it.slug) + '" aria-label="Decrease quantity" class="w-8 h-8 flex items-center justify-center hover:bg-surface-container text-primary">' + icon("remove", "text-label-lg") + "</button>" +
                '<span class="w-8 text-center font-label text-label-lg text-primary tabular-nums">' + Number(it.quantity) + "</span>" +
                '<button type="button" data-cart-inc="' + esc(it.slug) + '" aria-label="Increase quantity" class="w-8 h-8 flex items-center justify-center hover:bg-surface-container text-primary">' + icon("add", "text-label-lg") + "</button>" +
              "</div>" +
              '<span class="font-title text-title-md text-primary tabular-nums">' + formatINR(it.line_total) + "</span>" +
            "</div>" +
          "</div>" +
        "</div>";
      }).join("");
    }
    var dRow = $("#cart-drawer-discount-row");
    if (dRow) {
      if (cart.discount > 0) {
        dRow.hidden = false;
        var dv = $("#cart-drawer-discount");
        if (dv) dv.textContent = "-" + formatINR(cart.discount);
      } else {
        dRow.hidden = true;
      }
    }
    setText("#cart-subtotal", formatINR(cart.total != null ? cart.total : cart.subtotal));
    setText("#cart-drawer-total-label", cart.discount > 0 ? "Total" : "Subtotal");
    var input = $("#cart-coupon-input");
    if (input && document.activeElement !== input) input.value = cart.coupon || "";
  }

  async function refreshCart() {
    var r = await api("/api/cart");
    if (r.ok && r.data.cart) setCart(r.data.cart);
    return state.cart;
  }
  async function addToCart(slug, qty) {
    if (!slug) return false;
    var r = await api("/api/cart/items", { method: "POST", body: { slug: slug, quantity: qty || 1 } });
    if (r.data && r.data.cart) setCart(r.data.cart);
    toast(r.data.message || (r.ok ? "Added to bag." : "Couldn't add that watch."));
    return r.ok;
  }
  async function updateCartItem(slug, qty) {
    if (qty < 1) return removeCartItem(slug);
    var r = await api("/api/cart/items/" + encodeURIComponent(slug), { method: "PATCH", body: { quantity: qty } });
    if (r.data && r.data.cart) setCart(r.data.cart);
    if (!r.ok) toast(r.data.message || "Could not update quantity.");
    return r.ok;
  }
  async function removeCartItem(slug) {
    var r = await api("/api/cart/items/" + encodeURIComponent(slug), { method: "DELETE" });
    if (r.data && r.data.cart) setCart(r.data.cart);
    toast(r.data.message || (r.ok ? "Removed from bag." : "Could not remove that watch."));
    return r.ok;
  }
  function showCouponMsg(el, msg, ok) {
    if (!el) return;
    if (!msg) { el.hidden = true; el.textContent = ""; return; }
    el.hidden = false;
    el.textContent = msg;
    el.classList.toggle("text-success", !!ok);
    el.classList.toggle("text-error", !ok);
  }
  async function applyCoupon(code, msgEl) {
    code = String(code || "").trim().toUpperCase();
    if (code.length < 2) {
      var m0 = "Enter a valid promo code (try VERSE10).";
      showCouponMsg(msgEl, m0, false);
      toast(m0);
      return false;
    }
    var r = await api("/api/cart/coupon", { method: "POST", body: { code: code } });
    if (r.data && r.data.cart) setCart(r.data.cart);
    var msg = r.data.message || (r.ok ? "Coupon applied." : "That coupon isn't valid.");
    showCouponMsg(msgEl, msg, r.ok);
    toast(msg);
    return r.ok;
  }
  async function removeCoupon() {
    var r = await api("/api/cart/coupon", { method: "DELETE" });
    if (r.data && r.data.cart) setCart(r.data.cart);
    toast(r.data.message || "Coupon removed.");
    return r.ok;
  }

  // -------------------------------------------------------------------------
  // Wishlist
  // -------------------------------------------------------------------------
  function setWishlist(wl) {
    if (!wl) return;
    state.wishlist = wl;
    updateBadges();
    renderWishlistDrawer();
    syncWishlistHearts();
    emit("wishlist:updated", wl);
  }
  function renderWishlistDrawer() {
    var list = $("#wishlist-items-list");
    if (!list) return;
    var wl = state.wishlist || { items: [], count: 0 };
    if (!wl.items || !wl.items.length) {
      list.innerHTML =
        '<div class="flex flex-col items-center justify-center text-center gap-3 py-10">' +
        '<span class="material-symbols-outlined text-display-lg text-on-surface-variant" aria-hidden="true">favorite</span>' +
        '<p class="font-body text-body-md text-on-surface-variant">Your wishlist is empty. Tap the heart on any watch to save it for later.</p>' +
        '<a href="/watches" class="inline-flex items-center gap-1.5 px-gutter-md py-2 rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-on-surface-variant transition-colors">' +
        '<span>Explore Watches</span>' + icon("arrow_forward", "text-title-md") + "</a></div>";
      return;
    }
    list.innerHTML = wl.items.map(function (it) {
      return '<div class="flex gap-gutter-md pb-gutter-md border-b border-outline-variant last:border-b-0 last:pb-0">' +
        '<a href="/watches/' + encodeURIComponent(it.slug) + '" class="shrink-0">' +
        '<img src="' + esc(it.image) + '" alt="' + esc(it.name) + '" class="w-20 h-20 object-cover rounded-sm bg-surface-card border border-outline-variant"></a>' +
        '<div class="flex-1 min-w-0 flex flex-col gap-1.5">' +
          '<p class="font-label text-label-sm text-secondary uppercase tracking-wider">' + esc(it.brand || "") + "</p>" +
          '<a href="/watches/' + encodeURIComponent(it.slug) + '" class="font-title text-title-md text-primary hover:underline truncate">' + esc(it.name) + "</a>" +
          '<p class="font-body text-body-md text-primary tabular-nums">' + formatINR(it.price) + ' <span class="text-on-surface-variant line-through text-label-sm">' + formatINR(it.mrp) + "</span></p>" +
          '<div class="flex flex-wrap gap-2 pt-1">' +
            '<button type="button" data-wishlist-move="' + esc(it.slug) + '" class="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-primary text-on-primary font-label text-label-sm hover:bg-on-surface-variant transition-colors">' + icon("shopping_bag", "text-label-lg") + "<span>Move to Bag</span></button>" +
            '<button type="button" data-wishlist-remove="' + esc(it.slug) + '" class="inline-flex items-center gap-1 px-3 py-1.5 rounded-full border border-outline-variant text-on-surface-variant font-label text-label-sm hover:border-error hover:text-error transition-colors">Remove</button>' +
          "</div>" +
        "</div>" +
      "</div>";
    }).join("");
  }
  function syncWishlistHearts() {
    $$("[data-toggle-wish]").forEach(function (btn) {
      var slug = btn.getAttribute("data-toggle-wish");
      var saved = isSaved(slug);
      var ic = btn.querySelector(".material-symbols-outlined");
      if (ic) {
        ic.textContent = saved ? "favorite" : "favorite_border";
        ic.classList.toggle("text-error", saved);
        ic.style.fontVariationSettings = saved ? "'FILL' 1" : "'FILL' 0";
      }
      btn.setAttribute("aria-pressed", saved ? "true" : "false");
    });
    syncAiWishButtons();
    syncQuickViewWishlist();
  }
  function syncAiWishButtons() {
    $$("[data-ai-wish]").forEach(function (btn) {
      var slug = btn.getAttribute("data-ai-wish");
      var saved = isSaved(slug);
      btn.setAttribute("aria-label", saved ? "Remove from wishlist" : "Save to wishlist");
      btn.classList.toggle("border-error", saved);
      btn.classList.toggle("text-error", saved);
      btn.classList.toggle("border-outline-variant", !saved);
      btn.classList.toggle("text-on-surface", !saved);
      btn.innerHTML = icon(saved ? "favorite" : "favorite_border", "text-label-lg");
    });
  }
  async function refreshWishlist() {
    var r = await api("/api/wishlist");
    if (r.ok && r.data.wishlist) setWishlist(r.data.wishlist);
    return state.wishlist;
  }
  async function toggleWishlist(slug) {
    if (!slug) return null;
    var r = await api("/api/wishlist/toggle", { method: "POST", body: { slug: slug } });
    if (r.data && r.data.wishlist) setWishlist(r.data.wishlist);
    toast(r.data.message || (r.ok ? "Wishlist updated." : "Could not update wishlist."));
    return r.ok ? !!r.data.saved : null;
  }
  async function removeWishlist(slug) {
    var r = await api("/api/wishlist/items/" + encodeURIComponent(slug), { method: "DELETE" });
    if (r.data && r.data.wishlist) setWishlist(r.data.wishlist);
    toast(r.data.message || "Removed from wishlist.");
    return r.ok;
  }
  async function moveWishlist(slug) {
    var body = slug ? { slug: slug } : {};
    var r = await api("/api/wishlist/move", { method: "POST", body: body });
    if (r.data && r.data.cart) setCart(r.data.cart);
    if (r.data && r.data.wishlist) setWishlist(r.data.wishlist);
    toast(r.data.message || (r.ok ? "Moved to bag." : "Could not move to bag."));
    return r.ok;
  }

  // -------------------------------------------------------------------------
  // Drawers & modals
  // -------------------------------------------------------------------------
  function openCart() {
    closeWishlistDrawer();
    var b = $("#cart-drawer-backdrop");
    if (!b) return;
    if (state.cart) renderCartDrawer();
    b.hidden = false;
  }
  function closeCartDrawer() { hide($("#cart-drawer-backdrop")); }
  function openWishlistDrawer() {
    closeCartDrawer();
    var b = $("#wishlist-drawer-backdrop");
    if (!b) return;
    if (state.wishlist) renderWishlistDrawer();
    b.hidden = false;
  }
  function closeWishlistDrawer() { hide($("#wishlist-drawer-backdrop")); }

  // --- Quick view ----------------------------------------------------------
  var quickviewSlug = null;
  function syncQuickViewWishlist() {
    if (!quickviewSlug) return;
    var saved = isSaved(quickviewSlug);
    var ic = $("#qv-wishlist-icon");
    if (ic) {
      ic.textContent = saved ? "favorite" : "favorite_border";
      ic.classList.toggle("text-error", saved);
      ic.style.fontVariationSettings = saved ? "'FILL' 1" : "'FILL' 0";
    }
    var btn = $("#qv-wishlist-btn");
    if (btn) btn.setAttribute("aria-label", saved ? "Remove from wishlist" : "Add to wishlist");
  }
  async function openQuickView(productOrSlug) {
    var p = typeof productOrSlug === "string" ? getProduct(productOrSlug) : productOrSlug;
    if (!p) {
      var r = await api("/api/products/" + encodeURIComponent(productOrSlug));
      if (!r.ok || !r.data.product) { toast(r.data.message || "That watch could not be found."); return; }
      p = rememberProduct(r.data.product);
    }
    quickviewSlug = p.slug;
    var img = $("#qv-img");
    if (img) { img.src = p.image; img.alt = p.name; }
    setText("#qv-brand", p.brand_upper || String(p.brand || "").toUpperCase());
    var badge = $("#qv-badge");
    if (badge) {
      if (p.badge) { badge.textContent = p.badge; badge.hidden = false; } else { badge.hidden = true; }
    }
    setText("#qv-title", p.name);
    setText("#qv-specs", p.specs || [p.gender, p.category].filter(Boolean).join(" • "));
    setText("#qv-price", formatINR(p.price));
    setText("#qv-mrp", formatINR(p.mrp));
    setText("#qv-discount", p.discount || "");
    setText("#qv-desc", p.desc || p.description || "");
    var link = $("#qv-pdp-link");
    if (link) link.href = "/watches/" + encodeURIComponent(p.slug);
    syncQuickViewWishlist();
    show($("#quickview-backdrop"));
    emit("quickview:open", p);
  }
  function closeQuickView() { hide($("#quickview-backdrop")); }

  // --- Account modal -------------------------------------------------------
  function syncAccountForm() {
    var p = getProfile();
    var title = $("#account-modal-title");
    var form = $("#account-form");
    var submit = form ? form.querySelector('button[type="submit"]') : null;
    var signout = $("#account-signout-btn");
    if (title) title.textContent = p ? "Hi, " + firstNameOf(p.name) : "WatchVerse Account";
    if (submit) submit.textContent = p ? "Update Profile" : "Sign In & Unlock VERSE10";
    if (signout) {
      signout.hidden = !p;
      // The template ships the Tailwind `hidden` class on this button, so the
      // attribute alone is not enough to reveal it once a profile exists.
      signout.classList.toggle("hidden", !p);
    }
    var nameIn = $("#account-name-input");
    var emailIn = $("#account-email-input");
    if (nameIn) nameIn.value = p ? p.name : (nameIn.value || "");
    if (emailIn) emailIn.value = p ? (p.email || "") : (emailIn.value || "");
  }
  function openAccountModal() {
    syncAccountForm();
    show($("#account-modal-backdrop"));
    var nameIn = $("#account-name-input");
    // Focus synchronously: a delayed focus timer can steal focus while the user is
    // already typing their email, swallowing or misdirecting the input.
    if (nameIn && window.innerWidth >= 640) { try { nameIn.focus({ preventScroll: true }); } catch (e) { nameIn.focus(); } }
  }
  function closeAccountModal() { hide($("#account-modal-backdrop")); }

  // --- Orders / tracking modal --------------------------------------------
  function ensureOrdersModal() {
    var existing = $("#orders-modal-backdrop");
    if (existing) return existing;
    var b = document.createElement("div");
    b.id = "orders-modal-backdrop";
    b.className = "fixed inset-0 z-50 bg-primary/50 flex items-center justify-center p-gutter-md";
    b.hidden = true;
    b.innerHTML =
      '<div class="bg-surface border border-outline-variant rounded-lg max-w-lg w-full max-h-[85vh] flex flex-col overflow-hidden shadow-2xl">' +
        '<div class="px-gutter-lg py-gutter-md border-b border-outline-variant flex items-center justify-between gap-2">' +
          '<h3 class="font-headline text-headline-md text-primary">My Orders &amp; Tracking</h3>' +
          '<button type="button" data-close-orders aria-label="Close orders" class="w-8 h-8 rounded-full hover:bg-surface-container flex items-center justify-center">' + icon("close", "text-title-md") + "</button>" +
        "</div>" +
        '<div id="orders-modal-body" class="p-gutter-lg flex flex-col gap-gutter-md overflow-y-auto"></div>' +
      "</div>";
    document.body.appendChild(b);
    b.addEventListener("click", function (e) {
      if (e.target === b || (e.target.closest && e.target.closest("[data-close-orders]"))) closeOrdersModal();
    });
    return b;
  }
  function closeOrdersModal() { hide($("#orders-modal-backdrop")); }
  function orderCardHTML(o) {
    var items = (o.items || []).map(function (it) {
      return '<div class="flex items-center justify-between gap-2 font-body text-body-md">' +
        '<span class="text-on-surface truncate">' + esc(it.name) + ' <span class="text-on-surface-variant">× ' + Number(it.quantity) + "</span></span>" +
        '<span class="text-primary tabular-nums shrink-0">' + formatINR(it.line_total) + "</span></div>";
    }).join("");
    var paidTxn = o.transaction_ref ? " (" + esc(o.transaction_ref) + ")" : "";
    return '<article class="bg-surface-card border border-outline-variant rounded-md p-gutter-md flex flex-col gap-2">' +
      '<div class="flex flex-wrap items-center justify-between gap-2">' +
        '<div><p class="font-title text-title-md text-primary">' + esc(o.order_number) + "</p>" +
        '<p class="font-body text-label-sm text-on-surface-variant">' + esc((o.created_at || "").slice(0, 10)) + " • " + Number(o.item_count || 0) + " item(s)</p></div>" +
        '<span class="px-2.5 py-0.5 rounded-full bg-success-container text-on-success-container font-label text-label-sm">' + esc(o.status || "Confirmed") + "</span>" +
      "</div>" +
      '<div class="flex flex-col gap-1 pt-2 border-t border-outline-variant">' + items + "</div>" +
      '<div class="flex items-center justify-between pt-2 border-t border-outline-variant font-title text-title-md text-primary">' +
        "<span>Total</span><span class=\"tabular-nums\">" + formatINR(o.total) + "</span></div>" +
      '<div class="font-body text-label-sm text-on-surface-variant flex flex-col gap-0.5">' +
        "<span>Payment: " + esc(o.payment_method || "") + " — " + esc(o.payment_status || "") + paidTxn + "</span>" +
        "<span>Estimated delivery: " + esc(o.estimated_delivery || "2–4 business days") + "</span>" +
        "<span>Deliver to: " + esc(o.customer_name || "") + ", " + esc(o.address || "") + ", " + esc(o.city || "") + " — " + esc(o.pincode || "") + "</span>" +
      "</div>" +
    "</article>";
  }
  async function openOrdersModal() {
    var b = ensureOrdersModal();
    b.hidden = false;
    var body = $("#orders-modal-body");
    if (!body) return;
    body.innerHTML = '<p class="font-body text-body-md text-on-surface-variant text-center py-8">Loading your orders…</p>';
    var r = await api("/api/orders");
    var orders = (r.ok && r.data.orders) || [];
    if (!orders.length) {
      body.innerHTML =
        '<div class="flex flex-col items-center text-center gap-3 py-8">' +
        icon("receipt_long", "text-display-lg text-on-surface-variant") +
        '<p class="font-body text-body-md text-on-surface-variant">You haven’t placed any orders yet. When you check out, your order and tracking details will appear here.</p>' +
        '<a href="/watches" class="inline-flex items-center gap-1.5 px-gutter-md py-2 rounded-sm bg-primary text-on-primary font-label text-label-lg">Explore Watches</a></div>';
      return;
    }
    body.innerHTML = orders.map(orderCardHTML).join("");
  }

  // -------------------------------------------------------------------------
  // Copy promo / newsletter
  // -------------------------------------------------------------------------
  function copyPromo() {
    var code = "VERSE10";
    var finish = function (ok) {
      toast(ok ? "Code VERSE10 copied — 10% off your order!" : "Use code VERSE10 for 10% off your order.");
    };
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(code).then(function () { finish(true); }, function () { finish(false); });
        return;
      }
    } catch (e) { /* fall through */ }
    try {
      var ta = document.createElement("textarea");
      ta.value = code; ta.setAttribute("readonly", ""); ta.style.position = "fixed"; ta.style.opacity = "0";
      document.body.appendChild(ta); ta.select(); var ok = document.execCommand("copy"); ta.remove();
      finish(ok);
    } catch (e) { finish(false); }
  }

  // -------------------------------------------------------------------------
  // AI concierge widget
  // -------------------------------------------------------------------------
  var ai = { loaded: false, historyPromise: null, sending: false };

  function aiScroll() {
    var box = $("#ai-messages");
    if (box) box.scrollTop = box.scrollHeight;
  }
  function aiUserHTML(text) {
    return '<div class="self-end max-w-[85%] bg-primary text-on-primary px-3.5 py-2 rounded-md font-body text-body-md whitespace-pre-line">' + esc(text) + "</div>";
  }
  function aiAssistantHTML(message, meta) {
    meta = meta || {};
    var h = '<div class="self-start w-full flex flex-col gap-2">';
    h += '<div class="bg-surface-card border border-outline-variant rounded-md p-3 font-body text-body-md text-on-surface">';
    h += '<p class="whitespace-pre-line leading-relaxed">' + esc(message || "") + "</p>";

    var products = meta.products || [];
    if (products.length) {
      h += '<div class="mt-2.5 flex flex-col gap-2">';
      products.forEach(function (p) {
        var saved = isSaved(p.slug);
        h += '<div class="flex items-center justify-between gap-2 p-2 rounded-sm bg-surface-container-low border border-outline-variant">' +
          '<a href="/watches/' + encodeURIComponent(p.slug) + '" class="flex items-center gap-2.5 min-w-0 flex-1 group">' +
            '<img src="' + esc(p.image) + '" alt="' + esc(p.name) + '" class="w-11 h-11 rounded-sm object-cover shrink-0 bg-surface-card" loading="lazy">' +
            '<span class="min-w-0 flex flex-col">' +
              '<span class="font-title text-body-md font-semibold text-primary truncate group-hover:underline">' + esc(p.name) + "</span>" +
              '<span class="font-body text-label-sm text-on-surface-variant tabular-nums">' + formatINR(p.price) +
                ' <span class="line-through">' + formatINR(p.mrp) + '</span> <span class="text-success">' + esc(p.discount || "") + "</span></span>" +
            "</span>" +
          "</a>" +
          '<span class="flex items-center gap-1 shrink-0">' +
            '<button type="button" data-ai-view="' + esc(p.slug) + '" aria-label="Quick view ' + esc(p.name) + '" class="px-2 py-1.5 rounded-full border border-outline-variant bg-surface-card text-on-surface font-label text-label-sm hover:border-primary">View</button>' +
            (saved
              ? '<button type="button" data-ai-wish="' + esc(p.slug) + '" aria-label="Remove from wishlist" class="px-2 py-1.5 rounded-full border border-error text-error bg-surface-card font-label text-label-sm">' + icon("favorite", "text-label-lg") + "</button>"
              : '<button type="button" data-ai-wish="' + esc(p.slug) + '" aria-label="Save to wishlist" class="px-2 py-1.5 rounded-full border border-outline-variant bg-surface-card text-on-surface font-label text-label-sm hover:border-primary">' + icon("favorite_border", "text-label-lg") + "</button>") +
            '<button type="button" data-ai-add="' + esc(p.slug) + '" class="px-2.5 py-1.5 rounded-full bg-primary text-on-primary font-label text-label-sm hover:bg-on-surface-variant">+ Add</button>' +
          "</span>" +
        "</div>";
      });
      h += "</div>";
    }

    if (meta.order) {
      var o = meta.order;
      h += '<div class="mt-2.5 p-3 rounded-sm bg-success-container text-on-success-container border border-success/30 flex flex-col gap-1 text-body-md">' +
        '<div class="flex items-center justify-between gap-2">' +
          '<span class="font-title font-semibold">Order ' + esc(o.order_number || "") + "</span>" +
          '<span class="font-label text-label-sm px-2 py-0.5 rounded-full bg-success text-on-success">' + esc(o.status || "Confirmed") + "</span>" +
        "</div>" +
        "<span>" + Number(o.item_count || 0) + " item(s) • " + formatINR(o.total) + "</span>" +
        "<span>" + esc(o.payment_method || "") + " — " + esc(o.payment_status || "") + (o.transaction_ref ? " (" + esc(o.transaction_ref) + ")" : "") + "</span>" +
        "<span>Est. delivery: " + esc(o.estimated_delivery || "2–4 business days") + "</span>" +
        (o.coupon_code ? "<span>Coupon applied: " + esc(o.coupon_code) + "</span>" : "") +
        '<div class="flex flex-wrap gap-2 pt-1">' +
          '<button type="button" data-ai-orders class="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-surface-card text-primary font-label text-label-sm border border-success/40 hover:border-primary">' + icon("local_shipping", "text-label-lg") + "<span>Track order</span></button>" +
          '<a href="/checkout" class="inline-flex items-center gap-1 px-3 py-1 rounded-full bg-surface-card text-primary font-label text-label-sm border border-success/40 hover:border-primary">View bag</a>' +
        "</div>" +
      "</div>";
    }

    var links = meta.links || [];
    if (links.length) {
      h += '<div class="mt-2.5 flex flex-wrap gap-2">';
      links.forEach(function (l) {
        h += '<a href="' + esc(l.url || "#") + '" class="inline-flex items-center gap-1 px-3 py-1.5 rounded-full bg-surface-container border border-outline-variant font-label text-label-sm text-primary hover:border-primary">' +
          esc(l.label || "Open") + icon("arrow_forward", "text-label-lg") + "</a>";
      });
      h += "</div>";
    }

    var replies = meta.quick_replies || [];
    if (replies.length) {
      h += '<div class="mt-2.5 flex flex-wrap gap-1.5 pt-2 border-t border-outline-variant">';
      replies.forEach(function (q) {
        h += '<button type="button" data-ai-reply="' + esc(q) + '" class="px-2.5 py-1 rounded-full bg-surface-container border border-outline-variant font-label text-label-sm text-on-surface hover:border-primary transition-colors">' + esc(q) + "</button>";
      });
      h += "</div>";
    }
    h += "</div></div>";
    return h;
  }
  function aiWelcomeHTML() {
    return aiAssistantHTML(
      "Namaste! I’m WatchVerse AI, your personal watch concierge. I can find watches by budget, brand or style, compare models, manage your bag and wishlist, apply coupons like VERSE10, and even take your order right here. Ask me in English, Banglish or Bengali!",
      { quick_replies: ["Show watches under ₹5,000", "Best gold watches", "Compare Omega vs TAG Heuer", "Track my order"] }
    ).replace('class="self-start w-full flex flex-col gap-2"', 'class="self-start w-full flex flex-col gap-2" data-ai-welcome="1"');
  }
  function renderAiWelcome() {
    var box = $("#ai-messages");
    if (box) box.innerHTML = aiWelcomeHTML();
    aiScroll();
  }

  async function loadAiHistory() {
    var r = await api("/api/chat/history");
    ai.loaded = true;
    var box = $("#ai-messages");
    if (!box) return;
    if (!r.ok) { renderAiWelcome(); return; }
    if (r.data.cart) setCart(r.data.cart);
    if (r.data.wishlist) setWishlist(r.data.wishlist);
    var msgs = r.data.messages || [];
    if (!msgs.length) { renderAiWelcome(); return; }
    box.innerHTML = msgs.map(function (msg) {
      if (msg.role === "user") return aiUserHTML(msg.content);
      var meta = msg.meta || {};
      rememberProducts(meta.products || []);
      return aiAssistantHTML(msg.content, meta);
    }).join("");
    aiScroll();
  }

  function openAi(message) {
    var drawer = $("#ai-drawer");
    if (!drawer) return;
    drawer.hidden = false;
    hide($("#ai-fab"));
    closeCartDrawer();
    closeWishlistDrawer();
    if (!ai.loaded && !ai.historyPromise) {
      ai.historyPromise = loadAiHistory().catch(function () { renderAiWelcome(); }).then(function () { ai.historyPromise = null; });
    }
    aiScroll();
    if (message) {
      sendChat(message);
    } else if (window.innerWidth >= 640) {
      setTimeout(function () { var inp = $("#ai-chat-input"); if (inp && !drawer.hidden) inp.focus(); }, 60);
    }
  }
  function closeAi() {
    hide($("#ai-drawer"));
    show($("#ai-fab"));
  }

  async function sendChat(text) {
    text = String(text || "").trim();
    if (!text) return;
    var box = $("#ai-messages");
    if (!box) return;
    if (ai.historyPromise) { try { await ai.historyPromise; } catch (e) { /* ignore */ } }
    if (!ai.loaded) { ai.loaded = true; box.innerHTML = ""; }
    // Replace the welcome placeholder with the real conversation.
    var welcome = box.querySelector("[data-ai-welcome]");
    if (welcome) welcome.remove();
    box.insertAdjacentHTML("beforeend", '<div class="ai-real-msg">' + aiUserHTML(text) + "</div>");
    var tid = "ai-typing-" + Date.now() + "-" + Math.floor(Math.random() * 1e4);
    box.insertAdjacentHTML("beforeend",
      '<div id="' + tid + '" class="self-start inline-flex items-center gap-1.5 bg-surface-card border border-outline-variant rounded-md px-3.5 py-2 font-body text-body-md text-on-surface-variant">' +
      '<span class="inline-block w-1.5 h-1.5 rounded-full bg-secondary animate-bounce"></span>' +
      '<span class="inline-block w-1.5 h-1.5 rounded-full bg-secondary animate-bounce" style="animation-delay:120ms"></span>' +
      '<span class="inline-block w-1.5 h-1.5 rounded-full bg-secondary animate-bounce" style="animation-delay:240ms"></span>' +
      "<span class=\"ml-1\">Thinking…</span></div>");
    aiScroll();
    var submitBtn = $("#ai-chat-form button[type=submit]");
    if (submitBtn) submitBtn.disabled = true;

    var payload = { message: text, page: boot.page || "home" };
    if (boot.page === "product" && boot.slug) payload.product_slug = boot.slug;
    var r = await api("/api/chat", { method: "POST", body: payload });
    var typing = document.getElementById(tid);
    if (typing) typing.remove();
    if (submitBtn) submitBtn.disabled = false;

    if (!r.ok) {
      var errText = (r.data && r.data.message) || "I couldn’t reach the assistant just now. Please try again in a moment.";
      box.insertAdjacentHTML("beforeend", '<div class="ai-real-msg">' + aiAssistantHTML(errText, { quick_replies: ["Show watches under ₹5,000", "Track my order"] }) + "</div>");
      aiScroll();
      return;
    }
    var data = r.data || {};
    if (data.cart) setCart(data.cart);
    if (data.wishlist) setWishlist(data.wishlist);
    rememberProducts(data.products || []);
    box.insertAdjacentHTML("beforeend", '<div class="ai-real-msg">' + aiAssistantHTML(data.message, data) + "</div>");
    aiScroll();
    emit("chat:response", data);
    if (data.navigate) {
      setTimeout(function () { window.location.href = data.navigate; }, 700);
    }
  }

  async function resetAi() {
    var r = await api("/api/chat/reset", { method: "POST" });
    if (r.data && r.data.cart) setCart(r.data.cart);
    if (r.data && r.data.wishlist) setWishlist(r.data.wishlist);
    ai.loaded = true;
    renderAiWelcome();
    toast("Conversation reset. How can I help with your watch search?");
  }

  // -------------------------------------------------------------------------
  // Global event wiring
  // -------------------------------------------------------------------------
  function bindGlobal() {
    document.addEventListener("click", function (e) {
      var t = e.target;
      if (!t || !t.closest) return;

      // --- Cart drawer quantity / remove --------------------------------
      var dec = t.closest("[data-cart-dec]");
      if (dec && state.cart) {
        var dSlug = dec.getAttribute("data-cart-dec");
        var dItem = (state.cart.items || []).filter(function (x) { return x.slug === dSlug; })[0];
        if (dItem) updateCartItem(dSlug, dItem.quantity - 1);
        return;
      }
      var inc = t.closest("[data-cart-inc]");
      if (inc && state.cart) {
        var iSlug = inc.getAttribute("data-cart-inc");
        var iItem = (state.cart.items || []).filter(function (x) { return x.slug === iSlug; })[0];
        if (iItem) {
          if (iItem.quantity >= 10) { toast("You can add up to 10 units of this watch."); return; }
          updateCartItem(iSlug, iItem.quantity + 1);
        }
        return;
      }
      var crem = t.closest("[data-cart-remove]");
      if (crem) { removeCartItem(crem.getAttribute("data-cart-remove")); return; }

      // --- Wishlist drawer buttons --------------------------------------
      var wMove = t.closest("[data-wishlist-move]");
      if (wMove) { moveWishlist(wMove.getAttribute("data-wishlist-move")); return; }
      var wRem = t.closest("[data-wishlist-remove]");
      if (wRem) { removeWishlist(wRem.getAttribute("data-wishlist-remove")); return; }

      // --- Product cards (home / collection / related) ------------------
      var addCartBtn = t.closest("[data-add-cart]");
      if (addCartBtn) {
        e.preventDefault();
        addToCart(addCartBtn.getAttribute("data-add-cart"), 1);
        return;
      }
      var qvOpen = t.closest("[data-open-qv]");
      if (qvOpen) {
        e.preventDefault();
        openQuickView(qvOpen.getAttribute("data-open-qv"));
        return;
      }

      // --- Card / generic wishlist hearts -------------------------------
      var wishBtn = t.closest("[data-toggle-wish]");
      if (wishBtn) {
        e.preventDefault();
        toggleWishlist(wishBtn.getAttribute("data-toggle-wish"));
        return;
      }

      // --- AI message actions -------------------------------------------
      var aiAdd = t.closest("[data-ai-add]");
      if (aiAdd) { addToCart(aiAdd.getAttribute("data-ai-add"), 1); return; }
      var aiView = t.closest("[data-ai-view]");
      if (aiView) { e.preventDefault(); openQuickView(aiView.getAttribute("data-ai-view")); return; }
      var aiWish = t.closest("[data-ai-wish]");
      if (aiWish) {
        e.preventDefault();
        toggleWishlist(aiWish.getAttribute("data-ai-wish"));
        return;
      }
      var aiChip = t.closest("[data-ai-chip]");
      if (aiChip) {
        var chipText = aiChip.getAttribute("data-ai-chip");
        if ($("#ai-drawer").hidden) openAi(chipText); else sendChat(chipText);
        return;
      }
      var aiReply = t.closest("[data-ai-reply]");
      if (aiReply) { sendChat(aiReply.getAttribute("data-ai-reply")); return; }
      if (t.closest("[data-ai-orders]")) { openOrdersModal(); return; }

      // --- Open cart / wishlist drawers ---------------------------------
      if (t.closest("#cart-btn")) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        openCart();
        return;
      }
      if (t.closest("#wishlist-btn")) {
        if (e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return;
        e.preventDefault();
        openWishlistDrawer();
        return;
      }
      var openCartBtn = t.closest("[data-open-cart]");
      if (openCartBtn) { e.preventDefault(); openCart(); return; }
      var openWishBtn = t.closest("[data-open-wishlist]");
      if (openWishBtn) { e.preventDefault(); openWishlistDrawer(); return; }

      // --- AI open/close ------------------------------------------------
      if (t.closest("#ai-fab") || t.closest("#header-ai-btn") || t.closest("#footer-ai-btn") ||
          t.closest("#sidebar-open-ai-btn") || t.closest("[data-open-ai]")) {
        e.preventDefault();
        openAi();
        return;
      }
      if (t.closest("#ai-minimize-btn") || t.closest("#ai-close-btn")) { closeAi(); return; }
      if (t.closest("#ai-reset-btn")) { resetAi(); return; }

      // --- Drawer / modal close buttons & backdrops ---------------------
      if (t.closest("#close-cart-btn") || t.id === "cart-drawer-backdrop") { closeCartDrawer(); return; }
      if (t.closest("#close-wishlist-btn") || t.id === "wishlist-drawer-backdrop") { closeWishlistDrawer(); return; }
      if (t.closest("#close-qv-btn") || t.id === "quickview-backdrop") { closeQuickView(); return; }

      // --- Quick view actions -------------------------------------------
      if (t.closest("#qv-add-cart-btn")) {
        if (quickviewSlug) addToCart(quickviewSlug, 1);
        return;
      }
      if (t.closest("#qv-wishlist-btn")) {
        if (quickviewSlug) toggleWishlist(quickviewSlug);
        return;
      }

      // --- Account modal ------------------------------------------------
      if (t.closest("#account-btn") || t.closest("#privilege-signup-btn")) {
        e.preventDefault();
        openAccountModal();
        return;
      }
      if (t.closest("#close-account-btn") || t.id === "account-modal-backdrop") { closeAccountModal(); return; }
      if (t.closest("#account-signout-btn")) {
        saveProfile(null);
        syncAccountForm();
        closeAccountModal();
        toast("Signed out of your WatchVerse profile.");
        return;
      }
      if (t.closest("#menu-settings-btn")) { openAccountModal(); return; }

      // --- Orders / track order -----------------------------------------
      if (t.closest("#track-order-top-btn") || t.closest("#footer-track-btn") || t.closest("#menu-orders-btn")) {
        e.preventDefault();
        openOrdersModal();
        return;
      }

      // --- Promo copy / footer warranty ---------------------------------
      if (t.closest("#copy-promo-btn")) { copyPromo(); return; }
      if (t.closest("#footer-warranty-btn")) {
        toast("WatchVerse timepieces carry a 5-year international warranty (partner brands: 2 years). Register at support@watchverse.in.");
        return;
      }

      // --- Cart drawer coupon -------------------------------------------
      if (t.closest("#apply-coupon-btn")) {
        applyCoupon($("#cart-coupon-input") ? $("#cart-coupon-input").value : "", $("#cart-coupon-msg"));
        return;
      }

      // --- Mobile filter sidebar toggle (collection) --------------------
      var filterToggle = t.closest("[data-filters-toggle]");
      if (filterToggle) {
        var panel = $("#filters-panel");
        if (panel) panel.classList.toggle("hidden");
        return;
      }
    });

    // Escape closes overlays.
    document.addEventListener("keydown", function (e) {
      if (e.key !== "Escape") return;
      closeOrdersModal();
      closeQuickView();
      closeAccountModal();
      closeCartDrawer();
      closeWishlistDrawer();
      emit("escape");
    });

    // Cart drawer coupon Enter key.
    var couponInput = $("#cart-coupon-input");
    if (couponInput) {
      couponInput.addEventListener("keydown", function (e) {
        if (e.key === "Enter") {
          e.preventDefault();
          applyCoupon(couponInput.value, $("#cart-coupon-msg"));
        }
      });
    }

    // Account form.
    var accountForm = $("#account-form");
    if (accountForm) {
      accountForm.addEventListener("submit", function (e) {
        e.preventDefault();
        var name = ($("#account-name-input").value || "").trim();
        var email = ($("#account-email-input").value || "").trim();
        if (name.length < 2) { toast("Please enter your full name."); $("#account-name-input").focus(); return; }
        if (email.length < 3) { toast("Please enter your email or mobile number."); $("#account-email-input").focus(); return; }
        saveProfile({ name: name, email: email });
        syncAccountForm();
        closeAccountModal();
        toast("Welcome, " + firstNameOf(name) + "! Your profile is saved on this device.");
      });
    }

    // Newsletter form.
    var newsletter = $("#newsletter-form");
    if (newsletter) {
      newsletter.addEventListener("submit", function (e) {
        e.preventDefault();
        var emailEl = $("#newsletter-email");
        var val = emailEl ? emailEl.value.trim() : "";
        if (!/^\S+@\S+\.\S+$/.test(val)) { toast("Please enter a valid email address."); if (emailEl) emailEl.focus(); return; }
        try { localStorage.setItem("watchverse_newsletter", val); } catch (err) { /* ignore */ }
        toast("You’re on the Collector Dispatch list. Watch your inbox for private launches!");
        newsletter.reset();
      });
    }

    // Header search forms (collection page handles its own in watches.js).
    var headerForm = $("#header-search-form");
    if (headerForm) {
      headerForm.addEventListener("submit", function (e) {
        e.preventDefault();
        var q = (($("#search-input") || {}).value || "").trim();
        window.location.href = q ? "/watches?q=" + encodeURIComponent(q) : "/watches";
      });
    }
    var searchForm = $("#search-form");
    if (searchForm && boot.page !== "watches") {
      searchForm.addEventListener("submit", function (e) {
        e.preventDefault();
        var q = (($("#search-input") || {}).value || "").trim();
        window.location.href = q ? "/watches?q=" + encodeURIComponent(q) : "/watches";
      });
    }

    // AI form.
    var aiForm = $("#ai-chat-form");
    if (aiForm) {
      aiForm.addEventListener("submit", function (e) {
        e.preventDefault();
        var inp = $("#ai-chat-input");
        var text = inp ? inp.value.trim() : "";
        if (!text) return;
        inp.value = "";
        sendChat(text);
      });
    }
  }

  // -------------------------------------------------------------------------
  // Boot
  // -------------------------------------------------------------------------
  var readyResolve;
  var readyPromise = new Promise(function (resolve) { readyResolve = resolve; });

  function init() {
    if (boot.product) rememberProduct(boot.product);
    applyProfile();
    bindGlobal();

    state.ready = readyPromise;
    readyPromise.then(function (st) { emit("ready", st); });

    Promise.all([refreshCart(), refreshWishlist()]).then(function () {
      emit("data:loaded", state);
      readyResolve(state);
    });

    if (boot.page === "home" || boot.page === "watches") {
      openAi();
    } else {
      var fab = $("#ai-fab");
      if (fab) fab.hidden = false;
    }
  }

  // -------------------------------------------------------------------------
  // Public API
  // -------------------------------------------------------------------------
  window.WV = {
    boot: boot,
    state: state,
    ready: readyPromise,
    api: api,
    on: on, off: off, emit: emit,
    refreshCart: refreshCart, refreshWishlist: refreshWishlist,
    setCart: setCart, setWishlist: setWishlist,
    addToCart: addToCart, updateCartItem: updateCartItem, removeCartItem: removeCartItem,
    applyCoupon: applyCoupon, removeCoupon: removeCoupon,
    toggleWishlist: toggleWishlist, removeWishlist: removeWishlist, moveWishlist: moveWishlist,
    openCart: openCart, closeCartDrawer: closeCartDrawer,
    openWishlistDrawer: openWishlistDrawer, closeWishlistDrawer: closeWishlistDrawer,
    openQuickView: openQuickView, closeQuickView: closeQuickView,
    openAccountModal: openAccountModal, closeAccountModal: closeAccountModal,
    openOrdersModal: openOrdersModal, closeOrdersModal: closeOrdersModal,
    openAi: openAi, closeAi: closeAi, sendChat: sendChat, chat: sendChat,
    toast: toast, formatINR: formatINR, esc: esc, icon: icon,
    getProfile: getProfile, applyProfile: applyProfile,
    rememberProducts: rememberProducts, rememberProduct: rememberProduct, getProduct: getProduct,
    isSaved: isSaved,
    escapeHTML: esc
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
