/* WatchVerse cart & checkout page: bag view, coupon, address form, simulated order placement. */
(function () {
  "use strict";

  var WV = window.WV;
  if (!WV) return;

  var CHECKOUT_KEY = "watchverse_checkout";
  var currentView = "cart";
  var placing = false;
  var lastKnownCount = 0;

  // -------------------------------------------------------------------------
  // Helpers
  // -------------------------------------------------------------------------
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(v) { return WV.esc(v); }
  function inr(n) { return WV.formatINR(Math.round(Number(n) || 0)); }
  function setText(target, text) {
    var el = typeof target === "string" ? $(target) : target;
    if (el) el.textContent = text == null ? "" : String(text);
  }

  function cartData() {
    var c = WV.state.cart || {};
    var subtotal = Number(c.subtotal || 0);
    var discount = Number(c.discount || 0);
    return {
      items: Array.isArray(c.items) ? c.items : [],
      count: Number(c.count || 0),
      subtotal: subtotal,
      discount: discount,
      total: Number(c.total != null ? c.total : Math.max(0, subtotal - discount)),
      coupon: String(c.coupon || ""),
      coupon_percent: Number(c.coupon_percent || 0)
    };
  }

  // -------------------------------------------------------------------------
  // Markup builders
  // -------------------------------------------------------------------------
  function cartItemHTML(it) {
    var slug = String(it.slug || "");
    var href = "/watches/" + encodeURIComponent(slug);
    var qty = Number(it.quantity || 1);
    var price = Number(it.price || 0);
    var mrp = Number(it.mrp || 0);
    var lineTotal = Number(it.line_total != null ? it.line_total : price * qty);
    var stock = Number(it.stock == null ? 99 : it.stock);
    var offPct = mrp > price ? Math.round(((mrp - price) / mrp) * 100) : 0;
    return (
      '<article data-cart-item="' + esc(slug) + '" class="wv-line-item bg-surface-card border border-outline-variant rounded-lg p-gutter-md flex flex-col sm:flex-row gap-gutter-md">' +
        '<a href="' + href + '" class="w-full sm:w-28 h-44 sm:h-28 rounded-md overflow-hidden bg-surface-container shrink-0 block" aria-label="View ' + esc(it.name) + '">' +
          '<img src="' + esc(it.image || "") + '" alt="' + esc(it.name) + '" class="w-full h-full object-cover">' +
        "</a>" +
        '<div class="flex-1 min-w-0 flex flex-col gap-2">' +
          '<div class="flex items-start justify-between gap-2">' +
            '<div class="min-w-0">' +
              '<span class="font-label text-label-sm tracking-widest uppercase text-secondary">' + esc(it.brand || "") + "</span>" +
              '<h3 class="font-title text-title-md text-primary"><a href="' + href + '" class="hover:text-secondary transition-colors">' + esc(it.name) + "</a></h3>" +
              '<p class="font-body text-label-sm text-on-surface-variant tabular-nums mt-0.5">' +
                inr(price) +
                (mrp > price ? ' <span class="line-through">' + inr(mrp) + "</span>" : "") +
                (offPct > 0 ? ' <span class="text-success font-semibold">(' + offPct + "% off)</span>" : "") +
              "</p>" +
            "</div>" +
            '<button type="button" data-cart-remove="' + esc(slug) + '" aria-label="Remove ' + esc(it.name) + ' from bag" class="w-8 h-8 rounded-full flex items-center justify-center text-on-surface-variant hover:bg-surface-container hover:text-error transition-colors shrink-0">' +
              '<span class="material-symbols-outlined text-title-md" aria-hidden="true">delete</span>' +
            "</button>" +
          "</div>" +
          '<div class="flex flex-wrap items-center justify-between gap-2 mt-auto pt-1">' +
            '<div class="inline-flex items-center rounded-sm border border-outline-variant bg-surface-container-low">' +
              '<button type="button" data-cart-dec="' + esc(slug) + '" aria-label="Decrease quantity of ' + esc(it.name) + '" class="w-8 h-8 flex items-center justify-center hover:bg-surface-container text-primary transition-colors">' +
                '<span class="material-symbols-outlined text-title-md" aria-hidden="true">remove</span>' +
              "</button>" +
              '<span class="w-9 text-center font-label text-label-lg text-primary tabular-nums" aria-live="polite">' + qty + "</span>" +
              '<button type="button" data-cart-inc="' + esc(slug) + '" aria-label="Increase quantity of ' + esc(it.name) + '" class="w-8 h-8 flex items-center justify-center hover:bg-surface-container text-primary transition-colors">' +
                '<span class="material-symbols-outlined text-title-md" aria-hidden="true">add</span>' +
              "</button>" +
            "</div>" +
            '<div class="flex flex-col items-end">' +
              (stock <= 5 ? '<span class="font-label text-label-sm text-error">Only ' + stock + " left</span>" : "") +
              '<span class="font-title text-title-md text-primary tabular-nums">' + inr(lineTotal) + "</span>" +
            "</div>" +
          "</div>" +
        "</div>" +
      "</article>"
    );
  }

  function emptyCartHTML() {
    return (
      '<div class="bg-surface-card border border-dashed border-outline-variant rounded-lg p-gutter-xl text-center flex flex-col items-center gap-gutter-sm">' +
        '<span class="w-14 h-14 rounded-full bg-surface-container flex items-center justify-center text-on-surface-variant" aria-hidden="true">' +
          '<span class="material-symbols-outlined text-headline-lg">shopping_bag</span>' +
        "</span>" +
        "<div>" +
          '<h3 class="font-headline text-headline-md text-primary">Your shopping bag is empty</h3>' +
          '<p class="font-body text-body-md text-on-surface-variant mt-1">Explore our collections and add a timepiece to see it here.</p>' +
        "</div>" +
        '<a href="/watches" class="inline-flex items-center gap-2 px-6 py-3 rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-secondary transition-colors">' +
          "<span>Explore Watches</span>" +
          '<span class="material-symbols-outlined text-title-md" aria-hidden="true">arrow_forward</span>' +
        "</a>" +
      "</div>"
    );
  }

  function checkoutItemHTML(it) {
    var qty = Number(it.quantity || 1);
    var price = Number(it.price || 0);
    var lineTotal = Number(it.line_total != null ? it.line_total : price * qty);
    return (
      '<div class="flex items-center justify-between gap-3 py-2 border-b border-outline-variant last:border-b-0">' +
        '<div class="flex items-center gap-3 min-w-0">' +
          '<img src="' + esc(it.image || "") + '" alt="' + esc(it.name) + '" class="w-12 h-12 rounded-sm object-cover bg-surface-container shrink-0">' +
          '<div class="min-w-0">' +
            '<p class="font-label text-label-lg text-primary truncate">' + esc(it.name) + "</p>" +
            '<p class="font-body text-label-sm text-on-surface-variant tabular-nums">Qty: ' + qty + " × " + inr(price) + "</p>" +
          "</div>" +
        "</div>" +
        '<span class="font-label text-label-lg text-primary tabular-nums shrink-0">' + inr(lineTotal) + "</span>" +
      "</div>"
    );
  }

  // -------------------------------------------------------------------------
  // Render
  // -------------------------------------------------------------------------
  function render() {
    var c = cartData();
    lastKnownCount = c.items.length;

    var itemsEl = $("#cart-page-items");
    if (itemsEl) itemsEl.innerHTML = c.items.length ? c.items.map(cartItemHTML).join("") : emptyCartHTML();

    var chkEl = $("#checkout-order-items");
    if (chkEl) {
      chkEl.innerHTML = c.items.length
        ? c.items.map(checkoutItemHTML).join("")
        : '<p class="font-body text-body-md text-on-surface-variant py-2">No items in your bag yet.</p>';
    }

    setText("#cart-sum-subtotal", inr(c.subtotal));
    setText("#cart-sum-total", inr(c.total));
    setText("#chk-subtotal", inr(c.subtotal));
    setText("#chk-total", inr(c.total));

    var hasDiscount = c.discount > 0;
    [["#cart-sum-discount-row", "#cart-sum-discount", "#cart-sum-coupon"], ["#chk-discount-row", "#chk-discount", "#chk-coupon"]].forEach(function (ids) {
      var row = $(ids[0]);
      if (row) row.hidden = !hasDiscount;
      setText(ids[1], "-" + inr(c.discount));
      setText(ids[2], c.coupon ? "(" + c.coupon + ")" : "");
    });

    // Promo code field + message
    var input = $("#cart-page-coupon-input");
    if (input) {
      if (c.coupon) input.value = c.coupon;
      else if (document.activeElement !== input) input.value = "";
    }
    var msg = $("#cart-page-coupon-msg");
    if (msg) {
      if (c.coupon && hasDiscount) {
        msg.hidden = false;
        msg.textContent = "Coupon " + c.coupon + " applied — " +
          (c.coupon_percent ? c.coupon_percent + "% off" : "discount") +
          " (" + inr(c.discount) + " saved).";
        msg.classList.remove("text-error");
        msg.classList.add("text-success");
      } else if (!c.coupon && msg.classList.contains("text-success")) {
        // Coupon was removed — clear the previous success note (keep any error note).
        msg.hidden = true;
        msg.textContent = "";
        msg.classList.remove("text-success");
      }
    }

    var empty = !c.items.length;
    var proceed = $("#proceed-checkout-btn");
    if (proceed) {
      proceed.classList.toggle("opacity-60", empty);
      proceed.setAttribute("aria-disabled", empty ? "true" : "false");
    }
    var confirmBtn = $("#confirm-place-order-btn");
    if (confirmBtn && !placing) {
      confirmBtn.classList.toggle("opacity-60", empty);
      confirmBtn.setAttribute("aria-disabled", empty ? "true" : "false");
    }
  }

  // -------------------------------------------------------------------------
  // View switching (cart <-> checkout)
  // -------------------------------------------------------------------------
  function viewFromLocation() {
    var v = null;
    try { v = new URLSearchParams(window.location.search).get("view"); } catch (e) { v = null; }
    if (v === "checkout") return "checkout";
    if (v === "cart") return "cart";
    // No ?view= means the bag view; never fall back to the boot snapshot, which can
    // be stale after the URL is normalized with history.replaceState.
    return "cart";
  }

  function showView(view, push) {
    view = view === "checkout" ? "checkout" : "cart";
    currentView = view;
    var cartSec = $("#cart-view");
    var chkSec = $("#checkout-view");
    if (cartSec) cartSec.hidden = view !== "cart";
    if (chkSec) chkSec.hidden = view !== "checkout";
    if (push) {
      try {
        window.history.pushState({ view: view }, "", view === "checkout" ? "/checkout?view=checkout" : "/checkout");
      } catch (e) { /* sandboxed history */ }
    }
    if (view === "checkout") {
      prefillCheckout();
      syncPayOptions();
    }
  }

  function scrollTop(smooth) {
    try { window.scrollTo({ top: 0, behavior: smooth ? "smooth" : "auto" }); }
    catch (e) { window.scrollTo(0, 0); }
  }

  // -------------------------------------------------------------------------
  // Delivery details prefill
  // -------------------------------------------------------------------------
  function loadSavedCheckout() {
    try {
      var raw = localStorage.getItem(CHECKOUT_KEY);
      if (raw) {
        var obj = JSON.parse(raw);
        if (obj && typeof obj === "object") return obj;
      }
    } catch (e) { /* ignore */ }
    return {};
  }

  function saveCheckoutDetails(details) {
    try { localStorage.setItem(CHECKOUT_KEY, JSON.stringify(details)); } catch (e) { /* ignore */ }
  }

  function prefillCheckout() {
    var saved = loadSavedCheckout();
    var profile = WV.getProfile() || {};
    var savedName = String(saved.name || "").trim();
    var profileName = String(profile.name || "").trim();
    var nameEl = $("#cust-name");
    if (nameEl) {
      var curName = String(nameEl.value || "").trim();
      // Profile name wins over a previously saved checkout name, while a name the
      // user typed manually for this order is preserved.
      if (!curName || curName === savedName) nameEl.value = profileName || savedName;
    }
    var pairs = [
      ["#cust-phone", saved.phone || ""],
      ["#cust-address", saved.address || ""],
      ["#cust-city", saved.city || ""],
      ["#cust-pincode", saved.pincode || ""]
    ];
    pairs.forEach(function (pair) {
      var el = $(pair[0]);
      if (el && !String(el.value || "").trim() && pair[1]) el.value = String(pair[1]);
    });
  }

  // -------------------------------------------------------------------------
  // Payment method styling
  // -------------------------------------------------------------------------
  function selectedPayment() {
    var checked = $('input[name="pay-method"]:checked');
    return checked ? checked.value : "Cash on Delivery";
  }

  function syncPayOptions() {
    $$(".pay-option").forEach(function (label) {
      var radio = label.querySelector('input[name="pay-method"]');
      var on = !!(radio && radio.checked);
      label.classList.toggle("is-selected", on);
      label.classList.toggle("border-2", on);
      label.classList.toggle("border-primary", on);
      label.classList.toggle("bg-surface-container-low", on);
      label.classList.toggle("border", !on);
      label.classList.toggle("border-outline-variant", !on);
      label.classList.toggle("bg-surface-card", !on);
    });
  }

  // -------------------------------------------------------------------------
  // Order placement
  // -------------------------------------------------------------------------
  function normalizePhone(raw) {
    var digits = String(raw || "").replace(/\D/g, "");
    if (digits.length === 12 && digits.indexOf("91") === 0) digits = digits.slice(2);
    else if (digits.length === 11 && digits.charAt(0) === "0") digits = digits.slice(1);
    return digits;
  }

  function fieldError(el, msg) {
    WV.toast(msg);
    if (el && el.focus) { try { el.focus({ preventScroll: false }); } catch (e) { el.focus(); } }
  }

  function setPlacing(on) {
    placing = !!on;
    var btn = $("#confirm-place-order-btn");
    if (!btn) return;
    btn.disabled = !!on;
    btn.classList.toggle("cursor-wait", !!on);
    var ic = btn.querySelector(".material-symbols-outlined");
    var spans = btn.querySelectorAll("span");
    var lbl = spans.length > 1 ? spans[1] : null;
    if (ic) ic.textContent = on ? "hourglass_top" : "check";
    if (lbl) lbl.textContent = on ? "Placing Order…" : "Confirm & Place Order";
    if (on) {
      btn.classList.add("opacity-60");
    } else {
      btn.classList.remove("opacity-60");
      btn.classList.toggle("opacity-60", !cartData().items.length);
    }
  }

  function resetForm() {
    var form = $("#checkout-form");
    if (form) form.reset();
    syncPayOptions();
  }

  async function handlePlaceOrder(e) {
    if (e) e.preventDefault();
    if (placing) return;

    var c = cartData();
    if (!c.items.length) {
      WV.toast("Your bag is empty — add a watch before placing an order.");
      showView("cart", true);
      return;
    }

    var nameEl = $("#cust-name"), phoneEl = $("#cust-phone"), addrEl = $("#cust-address");
    var cityEl = $("#cust-city"), pinEl = $("#cust-pincode");

    var name = String(nameEl ? nameEl.value : "").trim().replace(/\s+/g, " ");
    var phone = normalizePhone(phoneEl ? phoneEl.value : "");
    var address = String(addrEl ? addrEl.value : "").trim().replace(/\s+/g, " ");
    var city = String(cityEl ? cityEl.value : "").trim().replace(/\s+/g, " ");
    var pincode = String(pinEl ? pinEl.value : "").replace(/\D/g, "").slice(0, 6);
    if (pinEl) pinEl.value = pincode;

    if (name.length < 2) return fieldError(nameEl, "Please share your full name (at least 2 characters).");
    if (!/^[6-9]\d{9}$/.test(phone)) return fieldError(phoneEl, "Please enter a valid 10-digit Indian mobile number starting with 6-9.");
    if (address.length < 5) return fieldError(addrEl, "Please enter your full street address.");
    if (city.length < 2) return fieldError(cityEl, "Please enter your city.");
    if (!/^[1-9]\d{5}$/.test(pincode)) return fieldError(pinEl, "Please enter a valid 6-digit pincode.");

    var payment = selectedPayment();
    var payload = {
      name: name,
      phone: phone,
      address: address,
      city: city,
      pincode: pincode,
      payment_method: payment,
      coupon_code: c.coupon || ""
    };

    setPlacing(true);
    var r = await WV.api("/api/orders", { method: "POST", body: payload });
    setPlacing(false);

    if (!r.ok || !r.data || !r.data.ok) {
      if (r.data && r.data.cart) WV.setCart(r.data.cart);
      if (!cartData().items.length && currentView === "checkout") showView("cart", true);
      WV.toast((r.data && r.data.message) || "We couldn't place your order right now. Please try again.");
      return;
    }

    var order = r.data.order || {};
    saveCheckoutDetails({ name: name, phone: phone, address: address, city: city, pincode: pincode });

    // Switch to the (now empty) bag view before clearing the cart, then celebrate.
    resetForm();
    showView("cart", true);
    if (r.data.cart) WV.setCart(r.data.cart);
    render();
    openSuccessModal(order);
    WV.toast(r.data.message || ("Order " + (order.order_number || "") + " placed successfully!"));
  }

  // -------------------------------------------------------------------------
  // Success modal
  // -------------------------------------------------------------------------
  function openSuccessModal(order) {
    var modal = $("#order-success-modal");
    if (!modal) return;
    setText("#modal-order-id", "#" + (order.order_number || order.id || ""));
    setText("#modal-eta", order.estimated_delivery || "2–4 business days");

    var addr = [
      order.name || order.customer_name || "",
      order.address || "",
      [order.city || "", order.pincode || ""].filter(Boolean).join(" – ")
    ].filter(Boolean).join(", ");
    setText("#modal-address", addr || "—");

    var pay = order.payment_method || "Cash on Delivery";
    var bits = [pay];
    if (order.payment_status) bits.push(order.payment_status);
    if (order.transaction_ref) bits.push(order.transaction_ref);
    if (order.coupon_code) bits.push("Coupon " + order.coupon_code);
    if (Number(order.discount || 0) > 0) bits.push("Saved " + inr(order.discount));
    setText("#modal-payment", bits.join(" • "));

    modal.hidden = false;
    document.body.classList.add("wv-noscroll");
    var btn = $("#continue-shopping-btn");
    if (btn && btn.focus) { try { btn.focus({ preventScroll: true }); } catch (e) { /* ignore */ } }
  }

  function closeSuccessModal() {
    var modal = $("#order-success-modal");
    if (!modal || modal.hidden) return;
    modal.hidden = true;
    document.body.classList.remove("wv-noscroll");
  }

  // -------------------------------------------------------------------------
  // Coupon
  // -------------------------------------------------------------------------
  function bindCoupon() {
    var input = $("#cart-page-coupon-input");
    var btn = $("#cart-page-apply-coupon-btn");
    var msg = $("#cart-page-coupon-msg");

    function apply() {
      var code = String(input ? input.value : "").trim();
      if (!code) {
        if (msg) {
          msg.hidden = false;
          msg.textContent = "Enter a promo code (try VERSE10).";
          msg.classList.remove("text-success");
          msg.classList.add("text-error");
        }
        WV.toast("Enter a promo code (try VERSE10).");
        if (input) input.focus();
        return;
      }
      if (btn) { btn.disabled = true; btn.classList.add("opacity-60"); }
      WV.applyCoupon(code, msg).then(function () {
        if (btn) { btn.disabled = false; btn.classList.remove("opacity-60"); }
      });
    }

    if (btn) btn.addEventListener("click", apply);
    if (input) {
      input.addEventListener("keydown", function (e) {
        if (e.key === "Enter") { e.preventDefault(); apply(); }
      });
    }
  }

  // -------------------------------------------------------------------------
  // Wiring
  // -------------------------------------------------------------------------
  function bind() {
    var proceed = $("#proceed-checkout-btn");
    if (proceed) {
      proceed.addEventListener("click", function () {
        var c = cartData();
        if (!c.items.length) {
          WV.toast("Your bag is empty — add a watch before checkout.");
          return;
        }
        showView("checkout", true);
        scrollTop(false);
      });
    }

    var back = $("#return-to-cart-btn");
    if (back) back.addEventListener("click", function () { showView("cart", true); scrollTop(true); });

    function goCart() {
      if (currentView !== "cart") showView("cart", true);
      scrollTop(true);
    }
    var navPill = $("#nav-cart-pill");
    if (navPill) navPill.addEventListener("click", goCart);
    var headerToggle = $("#header-cart-toggle");
    if (headerToggle) headerToggle.addEventListener("click", goCart);
    var menuCart = $("#menu-cart-btn");
    if (menuCart) menuCart.addEventListener("click", goCart);

    var form = $("#checkout-form");
    if (form) form.addEventListener("submit", handlePlaceOrder);

    // Payment method radios
    document.addEventListener("change", function (e) {
      var t = e.target;
      if (t && t.name === "pay-method") syncPayOptions();
    });

    // Success modal dismissal
    var modal = $("#order-success-modal");
    if (modal) {
      modal.addEventListener("click", function (e) {
        if (e.target === modal) closeSuccessModal();
      });
    }
    var continueBtn = $("#continue-shopping-btn");
    if (continueBtn) {
      continueBtn.addEventListener("click", function () {
        closeSuccessModal();
        document.body.classList.remove("wv-noscroll");
      });
    }

    bindCoupon();

    window.addEventListener("popstate", function () {
      var v = viewFromLocation();
      if (v === "checkout" && !cartData().items.length) v = "cart";
      showView(v, false);
      scrollTop(false);
    });

    WV.on("escape", closeSuccessModal);
  }

  function init() {
    if (!document.getElementById("cart-view") || !document.getElementById("checkout-form")) return;

    bind();

    WV.on("cart:updated", function () {
      var had = lastKnownCount;
      render();
      if (currentView === "checkout" && had > 0 && !cartData().items.length) {
        var modal = $("#order-success-modal");
        if (!modal || modal.hidden) {
          showView("cart", true);
          WV.toast("Your bag is empty — add a watch to continue checkout.");
        }
      }
    });
    WV.on("profile:updated", function () { prefillCheckout(); });

    WV.ready.then(function () {
      render();
      syncPayOptions();
      prefillCheckout();
      var initial = viewFromLocation();
      if (initial === "checkout" && !cartData().items.length) {
        showView("cart", false);
        try { window.history.replaceState({ view: "cart" }, "", "/checkout"); } catch (e) { /* ignore */ }
      } else {
        showView(initial, false);
      }
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
