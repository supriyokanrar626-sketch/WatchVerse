/* WatchVerse product detail page: gallery, buy box, tabs, reviews, related, utility modals. */
(function () {
  "use strict";

  var WV = window.WV;
  if (!WV) return;

  var boot = WV.boot || {};

  // -------------------------------------------------------------------------
  // Tiny helpers
  // -------------------------------------------------------------------------
  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(v) { return WV.esc(v); }
  function inr(n) { return WV.formatINR(Math.round(Number(n) || 0)); }
  function setText(target, text) {
    var el = typeof target === "string" ? $(target) : target;
    if (el) el.textContent = text == null ? "" : String(text);
  }
  function fmtCount(n) { return Number(n || 0).toLocaleString("en-IN"); }
  function cap(s) {
    s = String(s || "").trim();
    return s ? s.charAt(0).toUpperCase() + s.slice(1) : "";
  }
  function lowerFirst(s) {
    s = String(s || "").trim();
    return s ? s.charAt(0).toLowerCase() + s.slice(1) : "";
  }
  function initialsOf(name) {
    var parts = String(name || "").trim().split(/\s+/).filter(Boolean);
    if (!parts.length) return "WV";
    if (parts.length === 1) return parts[0].slice(0, 2).toUpperCase();
    return (parts[0][0] + parts[parts.length - 1][0]).toUpperCase();
  }
  function starsHTML(rating, cls) {
    rating = Math.max(0, Math.min(5, Number(rating) || 0));
    var out = "";
    for (var i = 1; i <= 5; i++) {
      var full = rating >= i - 0.25;
      var half = !full && rating >= i - 0.75;
      var fill = full || half ? 1 : 0;
      var glyph = full ? "star" : (half ? "star_half" : "star");
      out += '<span class="material-symbols-outlined ' + (cls || "text-title-md") + '" style="font-variation-settings: \'FILL\' ' + fill + ';" aria-hidden="true">' + glyph + "</span>";
    }
    return out;
  }
  function shorten(text, maxWords) {
    var s = String(text || "")
      .replace(/\([^)]*\)/g, " ")
      .split(/ with |,| - | – |\//i)[0]
      .replace(/\s+/g, " ")
      .trim();
    if (!maxWords) return s;
    var words = s.split(" ");
    if (words.length > maxWords) s = words.slice(0, maxWords).join(" ");
    return s.replace(/[.;:]+$/, "");
  }
  function caseSize(text) {
    var m = String(text || "").match(/(\d+(?:\.\d+)?)\s?mm/i);
    return m ? m[1] + "mm" : shorten(text, 3);
  }
  function shortMovement(m) {
    m = String(m || "").replace(/\([^)]*\)/g, " ").replace(/\s+/g, " ").trim();
    if (/smart|digital/i.test(m)) return "Smart Digital";
    if (/quartz/i.test(m) && /chrono/i.test(m)) return "Quartz Chrono";
    if (/quartz/i.test(m)) return "Quartz";
    if (/automatic/i.test(m) && /chrono/i.test(m)) return "Automatic Chrono";
    if (/automatic/i.test(m)) return "Automatic";
    return m.split(" ").slice(0, 2).join(" ");
  }
  function deliveryLabel() {
    var d = new Date();
    d.setDate(d.getDate() + 2);
    var wd = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"][d.getDay()];
    var mon = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][d.getMonth()];
    return wd + ", " + mon + " " + d.getDate();
  }

  // -------------------------------------------------------------------------
  // State
  // -------------------------------------------------------------------------
  var slug = boot.slug || (boot.product && (boot.product.slug || boot.product.id)) || "";
  var product = boot.product || null;
  var gallery = [];
  var activeIdx = 0;
  var qty = 1;
  var maxQty = 10;
  var outOfStock = false;
  var reviewsData = [];
  var buying = false;
  var utilityCleanup = null;
  var lastUtilityFocus = null;

  // -------------------------------------------------------------------------
  // Gallery
  // -------------------------------------------------------------------------
  function padGallery(p) {
    var src = [];
    if (Array.isArray(p.gallery)) {
      src = p.gallery.filter(function (g) { return g && (g.src || typeof g === "string"); });
    }
    if (!src.length) src = [p.image || p.img || "/static/favicon.svg"];
    var labels = ["Main View", "Dial Detail", "Side Profile", "Clasp Detail"];
    var out = [];
    for (var i = 0; i < 4; i++) {
      var g = src[i % src.length];
      var itemSrc = typeof g === "string" ? g : g.src;
      out.push({ src: itemSrc, alt: (p.name || "Watch") + " — " + labels[i] });
    }
    return out;
  }

  function paintGallery() {
    if (!gallery.length) return;
    activeIdx = ((activeIdx % gallery.length) + gallery.length) % gallery.length;
    var cur = gallery[activeIdx];
    var main = $("#main-product-img");
    if (main) { main.src = cur.src; main.alt = cur.alt; }
    $$("#thumb-rail [data-thumb-idx]").forEach(function (btn) {
      var idx = Number(btn.getAttribute("data-thumb-idx"));
      var g = gallery[idx];
      var img = btn.querySelector("img");
      if (img && g) { img.src = g.src; img.alt = g.alt; }
      var on = idx === activeIdx;
      btn.classList.toggle("is-active", on);
      btn.classList.toggle("border-2", on);
      btn.classList.toggle("border-accent-gold", on);
      btn.classList.toggle("border", !on);
      btn.classList.toggle("border-outline-variant", !on);
      btn.classList.toggle("hover:border-primary", !on);
      btn.setAttribute("aria-current", on ? "true" : "false");
      btn.setAttribute("aria-pressed", on ? "true" : "false");
    });
    $$("#gallery-dots [data-dot-idx]").forEach(function (dot) {
      var idx = Number(dot.getAttribute("data-dot-idx"));
      var on = idx === activeIdx;
      dot.className = "gallery-dot " + (on
        ? "w-2.5 h-2.5 rounded-full bg-accent-gold transition-all"
        : "w-2 h-2 rounded-full bg-on-dark-banner/50 hover:bg-on-dark-banner transition-all");
      dot.setAttribute("aria-current", on ? "true" : "false");
    });
  }

  function setGalleryIndex(idx) {
    if (!gallery.length) return;
    activeIdx = ((Number(idx) || 0) % gallery.length + gallery.length) % gallery.length;
    paintGallery();
  }

  // -------------------------------------------------------------------------
  // Wishlist buttons
  // -------------------------------------------------------------------------
  function updateWishlistUI() {
    var saved = WV.isSaved(slug);
    var heroBtn = $("#hero-wishlist-btn");
    var heroIcon = $("#hero-wishlist-icon");
    if (heroIcon) {
      heroIcon.textContent = saved ? "favorite" : "favorite_border";
      heroIcon.style.fontVariationSettings = saved ? "'FILL' 1" : "'FILL' 0";
      heroIcon.classList.toggle("text-error", saved);
    }
    if (heroBtn) {
      heroBtn.setAttribute("aria-pressed", saved ? "true" : "false");
      heroBtn.setAttribute("aria-label", saved ? "Remove from wishlist" : "Add to wishlist");
    }
    var bbBtn = $("#buybox-wishlist-btn");
    var bbIcon = $("#buybox-wishlist-icon");
    var bbText = $("#buybox-wishlist-text");
    if (bbIcon) {
      bbIcon.textContent = saved ? "favorite" : "favorite_border";
      bbIcon.style.fontVariationSettings = saved ? "'FILL' 1" : "'FILL' 0";
    }
    if (bbText) bbText.textContent = saved ? "Saved to Wishlist" : "Add to Wishlist";
    if (bbBtn) {
      bbBtn.setAttribute("aria-pressed", saved ? "true" : "false");
      bbBtn.classList.toggle("text-error", saved);
    }
  }

  // -------------------------------------------------------------------------
  // Rating + reviews
  // -------------------------------------------------------------------------
  function updateRatingUI() {
    var rating = Number((product && product.rating) || 0);
    var rc = Number((product && (product.reviews_count != null ? product.reviews_count : product.reviews)) || 0);
    setText("#product-rating", rating.toFixed(1));
    var stars = $("#product-stars");
    if (stars) {
      stars.innerHTML = starsHTML(rating, "text-title-md");
      stars.setAttribute("aria-label", rating.toFixed(1) + " out of 5 stars");
    }
    var jump = $("#jump-reviews-btn");
    if (jump) jump.textContent = fmtCount(rc) + (rc === 1 ? " Review" : " Reviews");
    var tab = $("#tab-reviews-btn");
    if (tab) tab.textContent = rc ? "Reviews (" + fmtCount(rc) + ")" : "Reviews";
    setText("#reviews-avg", rating.toFixed(1));
    var rs = $("#reviews-stars");
    if (rs) {
      rs.innerHTML = starsHTML(rating, "text-title-md");
      rs.setAttribute("aria-label", rating.toFixed(1) + " out of 5 stars");
    }
    setText("#reviews-count-label", "Based on " + fmtCount(rc) + (rc === 1 ? " verified review" : " verified reviews"));
  }

  function reviewCardHTML(r) {
    var rating = Math.max(1, Math.min(5, Number(r.rating) || 5));
    var author = String(r.author || "WatchVerse Customer");
    var title = String(r.title || "").trim();
    var when = r.date_label || "";
    var meta = (r.verified ? "Verified Buyer" : "Customer") + (when ? " • " + when : "");
    return (
      '<article class="bg-surface-card border border-outline-variant rounded-md p-gutter-md flex flex-col gap-2.5">' +
        '<div class="flex items-start justify-between gap-3">' +
          '<div class="flex items-center gap-2.5 min-w-0">' +
            '<span class="w-9 h-9 rounded-full bg-dark-banner text-accent-gold-light font-label text-label-lg flex items-center justify-center shrink-0" aria-hidden="true">' + esc(initialsOf(author)) + "</span>" +
            '<div class="min-w-0">' +
              '<p class="font-label text-label-lg text-primary truncate">' + esc(author) + "</p>" +
              '<p class="font-body text-label-sm text-on-surface-variant">' + esc(meta) + "</p>" +
            "</div>" +
          "</div>" +
          '<div class="flex items-center gap-0.5 text-accent-gold shrink-0" role="img" aria-label="' + rating + ' out of 5 stars">' + starsHTML(rating, "text-title-md") + "</div>" +
        "</div>" +
        (title ? '<p class="font-label text-label-lg text-primary">' + esc(title) + "</p>" : "") +
        '<p class="font-body text-body-md text-on-surface leading-relaxed">' + esc(r.text || "") + "</p>" +
      "</article>"
    );
  }

  function paintReviews() {
    var el = $("#reviews-list");
    if (!el) return;
    if (!reviewsData.length) {
      el.innerHTML =
        '<div class="bg-surface-card border border-dashed border-outline-variant rounded-md p-gutter-lg text-center font-body text-body-md text-on-surface-variant">' +
          "No written reviews yet. Be the first to share your experience." +
        "</div>";
      return;
    }
    el.innerHTML = reviewsData.map(reviewCardHTML).join("");
  }

  // -------------------------------------------------------------------------
  // Related products
  // -------------------------------------------------------------------------
  function relatedCardHTML(p) {
    var saved = WV.isSaved(p.slug);
    var href = "/watches/" + encodeURIComponent(p.slug);
    return (
      '<article class="bg-surface-card border border-outline-variant rounded-md p-3.5 flex items-stretch gap-3 hover:border-secondary transition-colors duration-state-change relative group">' +
        '<a href="' + href + '" class="w-20 sm:w-24 rounded-sm overflow-hidden bg-surface-container shrink-0 block" aria-label="' + esc(p.name) + '">' +
          '<img src="' + esc(p.image) + '" alt="' + esc(p.name) + '" loading="lazy" class="w-full h-full min-h-24 object-cover group-hover:scale-105 transition-transform duration-surface-enter">' +
        "</a>" +
        '<div class="flex-1 min-w-0 flex flex-col gap-1 pr-5">' +
          '<span class="font-label text-label-sm text-secondary uppercase tracking-wider truncate">' + esc(p.brand_upper || p.brand || "") + "</span>" +
          '<a href="' + href + '" class="font-label text-label-lg text-primary group-hover:text-secondary transition-colors truncate">' + esc(p.name) + "</a>" +
          '<p class="font-body text-label-sm text-on-surface-variant truncate">' + esc(p.subtitle || p.specs || "") + "</p>" +
          '<div class="flex items-center gap-1 font-label text-label-sm text-primary">' +
            '<span class="material-symbols-outlined text-title-md text-accent-gold" style="font-variation-settings: \'FILL\' 1;" aria-hidden="true">star</span>' +
            "<span>" + Number(p.rating || 0).toFixed(1) + "</span>" +
            '<span class="text-on-surface-variant">(' + fmtCount(p.reviews_count) + ")</span>" +
          "</div>" +
          '<div class="flex flex-wrap items-baseline gap-1.5">' +
            '<span class="font-label text-label-lg text-primary tabular-nums">' + inr(p.price) + "</span>" +
            '<span class="font-body text-label-sm text-on-surface-variant line-through tabular-nums">' + inr(p.mrp) + "</span>" +
            '<span class="px-1.5 py-0.5 rounded-sm bg-success-container text-on-success-container font-label text-label-sm">' + esc(p.discount || (Number(p.discount_pct || 0) + "% OFF")) + "</span>" +
          "</div>" +
          '<button type="button" data-add-cart="' + esc(p.slug) + '" class="mt-auto self-start font-label text-label-sm text-secondary hover:underline">+ Add to Bag</button>' +
        "</div>" +
        '<button type="button" data-toggle-wish="' + esc(p.slug) + '" aria-label="Toggle wishlist for ' + esc(p.name) + '" aria-pressed="' + (saved ? "true" : "false") + '" class="absolute top-3 right-3 w-7 h-7 rounded-full flex items-center justify-center hover:bg-surface-container transition-colors">' +
          '<span class="material-symbols-outlined text-title-md ' + (saved ? "text-error" : "text-on-surface-variant") + '"' + (saved ? ' style="font-variation-settings: \'FILL\' 1;"' : "") + ">" + (saved ? "favorite" : "favorite_border") + "</span>" +
        "</button>" +
      "</article>"
    );
  }

  function renderRelated(list) {
    var grid = $("#related-grid");
    if (!grid) return;
    var items = (list || []).slice(0, 4);
    if (!items.length) {
      grid.innerHTML = '<p class="font-body text-body-md text-on-surface-variant col-span-full">More exceptional timepieces are on their way. <a href="/watches" class="text-secondary underline">Browse all watches</a>.</p>';
      return;
    }
    WV.rememberProducts(items);
    grid.innerHTML = items.map(relatedCardHTML).join("");
  }

  // -------------------------------------------------------------------------
  // Product hydration
  // -------------------------------------------------------------------------
  function renderSpecs(p) {
    var grid = $("#specs-grid");
    if (!grid) return;
    var sd = p.specs_detail || {};
    var watchverse = String(p.brand || "").toLowerCase() === "watchverse";
    var rows = [
      ["Brand", p.brand],
      ["Collection", p.collection],
      ["Reference / SKU", p.sku],
      ["Category", p.category],
      ["Case", sd.case],
      ["Movement / Caliber", sd.movement || p.movement],
      ["Dial", sd.dial],
      ["Strap / Bracelet", sd.strap],
      ["Glass / Crystal", sd.glass],
      ["Water Resistance", sd.water_resistance],
      ["Power Reserve", sd.power_reserve],
      ["Functions", sd.functions],
      ["Warranty", watchverse ? "5-Year International WatchVerse Warranty" : "2-Year International Brand Warranty"],
      ["Box Contents", "Timepiece, numbered certificate, warranty card, manual, polishing cloth & signature gift box"]
    ].filter(function (row) { return row[1] && String(row[1]).trim() && String(row[1]).trim() !== "—"; });

    grid.innerHTML = rows.map(function (row) {
      return (
        '<div class="flex flex-col gap-1 pb-3 border-b border-outline-variant">' +
          '<span class="font-label text-label-sm text-on-surface-variant uppercase tracking-wider">' + esc(row[0]) + "</span>" +
          '<span class="font-body text-body-md text-on-surface">' + esc(row[1]) + "</span>" +
        "</div>"
      );
    }).join("");
  }

  function renderWarranty(p) {
    var panel = $("#tab-panel-warranty");
    if (!panel) return;
    var brand = String(p.brand || "WatchVerse");
    var watchverse = brand.toLowerCase() === "watchverse";
    var h3 = panel.querySelector("h3");
    var para = panel.querySelector("p.font-body");
    if (watchverse) {
      setText(h3, "5-Year International WatchVerse Warranty");
      setText(para, "Every WatchVerse timepiece is backed by a comprehensive 60-month movement and manufacturing warranty valid across all authorized WatchVerse boutiques in India and worldwide.");
    } else {
      setText(h3, "2-Year International " + brand + " Warranty");
      setText(para, brand + " timepieces are backed by a 2-year international warranty covering manufacturing and movement defects, valid across authorized " + brand + " service centres in India and worldwide.");
    }
  }

  function shortenDial(text) {
    return shorten(text, 4) || "Signature dial";
  }
  function shortenStrap(text) {
    return shorten(text, 6) || "Signature strap";
  }

  function hydrate(p) {
    if (!p) return;
    product = p;
    if (p.slug) slug = p.slug;
    WV.rememberProduct(p);

    var sd = p.specs_detail || {};
    document.title = (p.name || "Watch") + " — WatchVerse";

    // Breadcrumbs
    setText("#breadcrumb-title", p.name);
    var gEl = $("#breadcrumb-gender");
    if (gEl) {
      gEl.textContent = p.gender || "Watches";
      gEl.href = "/watches?gender=" + encodeURIComponent(p.gender || "");
    }
    var cEl = $("#breadcrumb-cat");
    if (cEl) {
      cEl.textContent = p.category || "All Watches";
      cEl.href = "/watches?category=" + encodeURIComponent(p.category || "");
    }

    // Title block
    setText("#product-brand", p.brand_upper || String(p.brand || "").toUpperCase());
    setText("#product-collection", String(p.collection || "Signature Collection").toUpperCase());
    setText("#product-title", p.name);
    setText("#product-subtitle", p.subtitle || p.category || "");
    setText("#product-quick-specs", p.specs || [p.gender, p.movement].filter(Boolean).join(" • "));

    // Rating / reviews snapshot
    updateRatingUI();

    // Price
    setText("#product-price", inr(p.price));
    setText("#product-mrp", inr(p.mrp));
    setText("#product-discount", p.discount || (Number(p.discount_pct || 0) + "% OFF"));
    setText("#emi-amount", inr(Math.round(Number(p.price || 0) / 12)) + "/month");

    // Badge
    var badge = $("#product-badge");
    if (badge) {
      if (p.badge) { badge.textContent = p.badge; badge.hidden = false; }
      else { badge.hidden = true; }
    }

    // Quick specs
    setText("#spec-case", caseSize(sd.case || p.specs || ""));
    setText("#spec-movement", shortMovement(p.movement || sd.movement || ""));
    setText("#spec-dial", shortenDial(sd.dial || ""));
    setText("#spec-strap", shortenStrap(sd.strap || ""));

    // Description paragraph
    var descEl = $("#product-desc");
    if (descEl) {
      var baseDesc = String(p.desc || p.description || "").trim();
      var extras = [];
      if (sd.movement && baseDesc.toLowerCase().indexOf(String(sd.movement).toLowerCase()) === -1) {
        extras.push("Inside beats " + lowerFirst(sd.movement) + ".");
      }
      if (sd.glass) {
        extras.push("The dial is protected by " + lowerFirst(sd.glass) + ", and the watch is rated " + (sd.water_resistance || "for everyday wear") + ".");
      }
      if (sd.strap) extras.push("Finished with " + lowerFirst(sd.strap) + ".");
      descEl.textContent = [baseDesc].concat(extras).join(" ").replace(/\s+/g, " ").trim();
    }

    // Highlights
    var hl = $("#product-highlights");
    if (hl) {
      var points = [sd.case, sd.movement, sd.glass, sd.water_resistance ? sd.water_resistance + " water resistance" : "", sd.strap]
        .filter(Boolean)
        .slice(0, 6)
        .map(cap);
      if (points.length) {
        hl.innerHTML = points.map(function (point) {
          return (
            '<li class="flex items-start gap-2 font-body text-body-md text-on-surface">' +
              '<span class="material-symbols-outlined text-title-md text-success shrink-0" aria-hidden="true">check_circle</span>' +
              "<span>" + esc(point) + "</span>" +
            "</li>"
          );
        }).join("");
      }
    }

    setText("#box-watch-name", p.name);
    renderSpecs(p);
    renderWarranty(p);

    // Gallery
    gallery = padGallery(p);
    paintGallery();

    // Stock + qty
    var stock = p.stock == null ? 10 : Number(p.stock);
    outOfStock = p.in_stock === false || stock <= 0;
    maxQty = outOfStock ? 0 : Math.max(1, Math.min(10, stock));
    qty = outOfStock ? 0 : Math.max(1, Math.min(qty || 1, maxQty));
    setText("#qty-val", String(Math.max(qty, outOfStock ? 0 : 1)));
    updateBuyButtons();

    updateWishlistUI();
  }

  function updateBuyButtons() {
    var addBtn = $("#add-to-cart-btn");
    if (addBtn) {
      addBtn.disabled = outOfStock;
      addBtn.setAttribute("aria-disabled", outOfStock ? "true" : "false");
      addBtn.classList.toggle("opacity-50", outOfStock);
      addBtn.classList.toggle("cursor-not-allowed", outOfStock);
      var addLabel = addBtn.querySelector("span");
      if (addLabel) addLabel.textContent = outOfStock ? "Out of Stock" : "Add to Cart";
    }
    var buyBtn = $("#buy-now-btn");
    if (buyBtn) {
      buyBtn.classList.toggle("opacity-50", outOfStock);
      buyBtn.classList.toggle("pointer-events-none", outOfStock);
      buyBtn.setAttribute("aria-disabled", outOfStock ? "true" : "false");
      var buyLabel = buyBtn.querySelector("span");
      if (buyLabel) buyLabel.textContent = outOfStock ? "Out of Stock" : "Buy Now";
    }
    var dec = $("#qty-dec"), inc = $("#qty-inc");
    if (dec) dec.disabled = outOfStock || qty <= 1;
    if (inc) inc.disabled = outOfStock || qty >= maxQty;
    [dec, inc].forEach(function (b) { if (b) b.classList.toggle("opacity-40", !!b.disabled); });
  }

  function setQty(next) {
    if (outOfStock) return;
    next = Math.max(1, Math.min(maxQty, next));
    qty = next;
    setText("#qty-val", String(qty));
    updateBuyButtons();
  }

  // -------------------------------------------------------------------------
  // Tabs
  // -------------------------------------------------------------------------
  function activateTab(name) {
    $$(".pdp-tab").forEach(function (tab) {
      var on = tab.getAttribute("data-tab") === name;
      tab.setAttribute("aria-selected", on ? "true" : "false");
      tab.setAttribute("tabindex", on ? "0" : "-1");
      tab.classList.toggle("border-accent-gold", on);
      tab.classList.toggle("text-primary", on);
      tab.classList.toggle("border-transparent", !on);
      tab.classList.toggle("text-on-surface-variant", !on);
    });
    $$(".tab-panel").forEach(function (panel) {
      panel.hidden = panel.id !== "tab-panel-" + name;
    });
  }

  // -------------------------------------------------------------------------
  // Share
  // -------------------------------------------------------------------------
  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.setAttribute("readonly", "");
    ta.style.position = "fixed";
    ta.style.top = "0";
    ta.style.left = "0";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }

  function shareProduct() {
    var url = window.location.href;
    var name = (product && product.name) || "this timepiece";
    var title = name + " — WatchVerse";
    function copyFallback() {
      var done = false;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(function () {
          WV.toast("Product link copied to clipboard.");
        }).catch(function () {
          WV.toast(fallbackCopy(url) ? "Product link copied to clipboard." : "Copy this link: " + url);
        });
      } else {
        done = fallbackCopy(url);
        WV.toast(done ? "Product link copied to clipboard." : "Copy this link: " + url);
      }
    }
    if (navigator.share) {
      navigator.share({ title: title, text: "Check out the " + name + " on WatchVerse", url: url }).catch(function (err) {
        if (err && err.name === "AbortError") return;
        copyFallback();
      });
      return;
    }
    copyFallback();
  }

  // -------------------------------------------------------------------------
  // Utility modals (360 spin, film, zoom, EMI)
  // -------------------------------------------------------------------------
  function runUtilityCleanup() {
    if (typeof utilityCleanup === "function") {
      try { utilityCleanup(); } catch (e) { /* ignore */ }
    }
    utilityCleanup = null;
  }

  function openUtilityModal(title, html, mount) {
    var back = $("#utility-modal-backdrop");
    var titleEl = $("#utility-modal-title");
    var body = $("#utility-modal-body");
    if (!back || !titleEl || !body) return;
    runUtilityCleanup();
    titleEl.textContent = title;
    body.innerHTML = html;
    back.hidden = false;
    lastUtilityFocus = document.activeElement;
    if (typeof mount === "function") mount(body);
    var closeBtn = $("#close-utility-modal");
    if (closeBtn && closeBtn.focus) { try { closeBtn.focus({ preventScroll: true }); } catch (e) { closeBtn.focus(); } }
  }

  function closeUtilityModal() {
    var back = $("#utility-modal-backdrop");
    if (!back || back.hidden) return;
    runUtilityCleanup();
    back.hidden = true;
    var body = $("#utility-modal-body");
    if (body) body.innerHTML = "";
    if (lastUtilityFocus && lastUtilityFocus.focus) {
      try { lastUtilityFocus.focus({ preventScroll: true }); } catch (e) { /* ignore */ }
    }
    lastUtilityFocus = null;
  }

  function openZoomModal() {
    var cur = gallery[activeIdx] || gallery[0];
    if (!cur) return;
    var html =
      '<div class="flex flex-col gap-3">' +
        '<div id="zoom-wrap" class="wv-zoom-wrap"><img id="zoom-img" src="' + esc(cur.src) + '" alt="' + esc(cur.alt) + '" style="width:100%"></div>' +
        '<div class="flex items-center gap-2.5">' +
          '<span class="material-symbols-outlined text-title-md text-on-surface-variant" aria-hidden="true">zoom_out</span>' +
          '<input id="zoom-range" type="range" min="100" max="260" step="5" value="100" aria-label="Zoom level" class="flex-1 min-w-0">' +
          '<span class="material-symbols-outlined text-title-md text-on-surface-variant" aria-hidden="true">zoom_in</span>' +
          '<span id="zoom-level" class="font-mono text-mono-sm text-on-surface-variant tabular-nums w-12 text-right">100%</span>' +
        "</div>" +
        '<p class="font-body text-label-sm text-on-surface-variant">Drag the slider (or click the image) to inspect case finishing, dial texture and strap craftsmanship up close.</p>' +
      "</div>";
    openUtilityModal("High-Resolution Zoom", html, function (body) {
      var img = $("#zoom-img", body), range = $("#zoom-range", body), level = $("#zoom-level", body), wrap = $("#zoom-wrap", body);
      if (!range) return;
      function apply() {
        var v = Number(range.value) || 100;
        if (img) img.style.width = v + "%";
        if (level) level.textContent = v + "%";
      }
      range.addEventListener("input", apply);
      if (img) {
        img.style.cursor = "zoom-in";
        img.addEventListener("click", function () {
          range.value = Number(range.value) >= 200 ? "100" : "200";
          apply();
          if (wrap) {
            if (Number(range.value) >= 200) {
              wrap.scrollLeft = Math.max(0, (wrap.scrollWidth - wrap.clientWidth) / 2);
              wrap.scrollTop = Math.max(0, (wrap.scrollHeight - wrap.clientHeight) / 2);
            } else {
              wrap.scrollLeft = 0;
              wrap.scrollTop = 0;
            }
          }
        });
      }
      apply();
    });
  }

  function openSpinModal() {
    if (!gallery.length) return;
    var start = activeIdx;
    var html =
      '<div class="flex flex-col gap-4">' +
        '<div class="wv-360-stage">' +
          '<img id="spin-img" src="' + esc(gallery[start].src) + '" alt="' + esc(gallery[start].alt) + '" draggable="false">' +
          '<span id="spin-label" class="absolute bottom-3 left-1/2 -translate-x-1/2 px-2.5 py-1 rounded-full bg-dark-banner/75 text-on-dark-banner font-label text-label-sm tabular-nums whitespace-nowrap">View ' + (start + 1) + " / " + gallery.length + "</span>" +
        "</div>" +
        '<div class="flex items-center gap-3">' +
          '<button type="button" id="spin-toggle" class="w-10 h-10 rounded-full bg-primary text-on-primary flex items-center justify-center shrink-0 hover:bg-secondary transition-colors" aria-label="Play 360 spin" aria-pressed="false">' +
            '<span class="material-symbols-outlined text-title-md" id="spin-toggle-icon" aria-hidden="true">play_arrow</span>' +
          "</button>" +
          '<input id="spin-range" type="range" min="0" max="' + (gallery.length - 1) + '" step="1" value="' + start + '" class="wv-360-range flex-1 min-w-0" aria-label="Rotate product">' +
        "</div>" +
        '<p class="font-body text-label-sm text-on-surface-variant text-center">Drag the slider or press play to explore every angle of the ' + esc((product && product.name) || "timepiece") + ".</p>" +
      "</div>";
    openUtilityModal("360° Interactive Spin", html, function (body) {
      var img = $("#spin-img", body), range = $("#spin-range", body), label = $("#spin-label", body);
      var toggle = $("#spin-toggle", body), iconEl = $("#spin-toggle-icon", body);
      var idx = start, timer = null;

      function paint(next) {
        idx = ((next % gallery.length) + gallery.length) % gallery.length;
        var g = gallery[idx];
        if (img) { img.src = g.src; img.alt = g.alt; }
        if (range) range.value = String(idx);
        if (label) label.textContent = "View " + (idx + 1) + " / " + gallery.length;
        setGalleryIndex(idx);
      }
      function stop() {
        if (timer) { clearInterval(timer); timer = null; }
        if (toggle) {
          toggle.setAttribute("aria-pressed", "false");
          toggle.setAttribute("aria-label", "Play 360 spin");
          toggle.classList.remove("bg-secondary");
          toggle.classList.add("bg-primary");
        }
        if (iconEl) iconEl.textContent = "play_arrow";
      }
      if (range) {
        range.addEventListener("input", function () { stop(); paint(Number(range.value) || 0); });
      }
      if (toggle) {
        toggle.addEventListener("click", function () {
          if (timer) { stop(); return; }
          toggle.setAttribute("aria-pressed", "true");
          toggle.setAttribute("aria-label", "Pause 360 spin");
          toggle.classList.remove("bg-primary");
          toggle.classList.add("bg-secondary");
          if (iconEl) iconEl.textContent = "pause";
          timer = setInterval(function () { paint(idx + 1); }, 850);
        });
      }
      utilityCleanup = function () { if (timer) { clearInterval(timer); timer = null; } };
    });
  }

  function openVideoModal() {
    var p = product || {};
    var sd = p.specs_detail || {};
    var poster = (gallery[0] && gallery[0].src) || p.image || "";
    var caption = "Craftsmanship Film — " + (p.name || "WatchVerse");
    var story = [sd.movement, sd.case, sd.glass].filter(Boolean).join(". ");
    var html =
      '<div class="flex flex-col gap-4">' +
        '<div class="wv-video-stage" id="film-stage">' +
          '<img src="' + esc(poster) + '" alt="' + esc(caption) + '">' +
          '<div class="absolute inset-0 flex items-center justify-center">' +
            '<button type="button" id="film-toggle" class="w-14 h-14 rounded-full bg-dark-banner/70 border border-on-dark-banner/30 text-on-dark-banner flex items-center justify-center backdrop-blur-xs hover:bg-dark-banner transition-colors" aria-label="Play craftsmanship film" aria-pressed="false">' +
              '<span class="material-symbols-outlined text-headline-lg" id="film-icon" aria-hidden="true">play_arrow</span>' +
            "</button>" +
          "</div>" +
          '<span id="film-time" class="absolute top-3 right-3 px-2 py-0.5 rounded-sm bg-dark-banner/70 text-on-dark-banner font-label text-label-sm tabular-nums">0:00 / 0:15</span>' +
          '<div id="film-progress" class="absolute left-0 bottom-0 h-0.5 bg-accent-gold" style="width:0%"></div>' +
          '<div class="wv-video-caption">' + esc(caption) + "</div>" +
        "</div>" +
        '<div class="flex flex-col gap-1.5">' +
          '<h4 class="font-headline text-headline-md text-primary">' + esc(p.name || "") + "</h4>" +
          '<p class="font-body text-body-md text-on-surface-variant">' + esc(story ? story + "." : "A closer look at the craftsmanship behind this timepiece.") + "</p>" +
        "</div>" +
      "</div>";
    openUtilityModal("Craftsmanship Film", html, function (body) {
      var stage = $("#film-stage", body), toggle = $("#film-toggle", body), iconEl = $("#film-icon", body);
      var bar = $("#film-progress", body), time = $("#film-time", body);
      var TOTAL = 15, elapsed = 0, timer = null;
      function fmt(sec) {
        sec = Math.max(0, Math.min(TOTAL, Math.floor(sec)));
        return "0:" + (sec < 10 ? "0" : "") + sec;
      }
      function render() {
        var pct = Math.min(100, (elapsed / TOTAL) * 100);
        if (bar) bar.style.width = pct + "%";
        if (time) time.textContent = fmt(elapsed) + " / " + fmt(TOTAL);
      }
      function stop(ended) {
        if (timer) { clearInterval(timer); timer = null; }
        if (stage) stage.classList.remove("is-playing");
        if (toggle) {
          toggle.setAttribute("aria-pressed", "false");
          toggle.setAttribute("aria-label", ended ? "Replay craftsmanship film" : "Play craftsmanship film");
        }
        if (ended) {
          elapsed = 0;
          render();
          if (iconEl) iconEl.textContent = "replay";
        } else if (iconEl) {
          iconEl.textContent = "play_arrow";
        }
      }
      function start() {
        if (elapsed >= TOTAL) elapsed = 0;
        if (stage) stage.classList.add("is-playing");
        if (toggle) {
          toggle.setAttribute("aria-pressed", "true");
          toggle.setAttribute("aria-label", "Pause craftsmanship film");
        }
        if (iconEl) iconEl.textContent = "pause";
        timer = setInterval(function () {
          elapsed += 0.25;
          if (elapsed >= TOTAL) {
            elapsed = TOTAL;
            render();
            stop(true);
            return;
          }
          render();
        }, 250);
      }
      if (toggle) toggle.addEventListener("click", function () { if (timer) stop(false); else start(); });
      render();
      utilityCleanup = function () { if (timer) { clearInterval(timer); timer = null; } };
    });
  }

  function openEmiModal() {
    var price = Number((product && product.price) || 0);
    var tenures = [3, 6, 9, 12];
    var rows = tenures.map(function (m) {
      var emi = Math.ceil(price / m);
      return (
        "<tr>" +
          '<td class="tabular-nums font-label text-label-lg text-primary">' + m + " months</td>" +
          '<td class="tabular-nums font-label text-label-lg text-primary">' + inr(emi) + "/mo</td>" +
          '<td class="tabular-nums font-label text-label-lg text-primary">' + inr(price) + ' <span class="text-success text-label-sm">No Cost</span></td>' +
        "</tr>"
      );
    }).join("");
    var html =
      '<div class="flex flex-col gap-4">' +
        '<p class="font-body text-body-md text-on-surface-variant">Split ' + inr(price) + " into easy monthly instalments with <strong class=\"text-primary\">No Cost EMI</strong> on select credit cards. No extra interest — you pay exactly " + inr(price) + ".</p>" +
        '<div class="overflow-x-auto rounded-md border border-outline-variant">' +
          '<table class="wv-emi-table">' +
            "<thead><tr><th>Tenure</th><th>Monthly EMI</th><th>Total Payable</th></tr></thead>" +
            "<tbody>" + rows + "</tbody>" +
          "</table>" +
        "</div>" +
        (price < 5000
          ? '<p class="font-body text-label-sm text-on-surface-variant">No Cost EMI is available on orders of ₹5,000 and above. Standard card EMI may still be offered by your bank.</p>'
          : "") +
        '<div class="flex flex-col gap-2">' +
          '<h5 class="font-label text-label-lg text-primary">Bank &amp; Card Offers</h5>' +
          '<ul class="flex flex-col gap-2 font-body text-body-md text-on-surface">' +
            '<li class="flex items-start gap-2"><span class="material-symbols-outlined text-title-md text-secondary shrink-0" aria-hidden="true">sell</span><span>HDFC / ICICI Credit Cards: extra ₹2,500 instant discount on 6-month+ EMI.</span></li>' +
            '<li class="flex items-start gap-2"><span class="material-symbols-outlined text-title-md text-secondary shrink-0" aria-hidden="true">sell</span><span>Axis Bank Cards: ₹1,500 instant cashback on 3-month+ EMI.</span></li>' +
            '<li class="flex items-start gap-2"><span class="material-symbols-outlined text-title-md text-secondary shrink-0" aria-hidden="true">sell</span><span>Standard Chartered: 10% instant discount (up to ₹3,000) on 9-month+ EMI.</span></li>' +
          "</ul>" +
        "</div>" +
        '<p class="font-body text-label-sm text-on-surface-variant">EMI plans are subject to bank approval and card eligibility. Offer values shown are indicative.</p>' +
      "</div>";
    openUtilityModal("No Cost EMI & Bank Offers", html);
  }

  // -------------------------------------------------------------------------
  // Actions
  // -------------------------------------------------------------------------
  function bindReviewForm() {
    var form = $("#review-form");
    if (!form) return;
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var authorEl = $("#review-author"), textEl = $("#review-text"), ratingEl = $("#review-rating");
      var author = String(authorEl ? authorEl.value : "").trim().replace(/\s+/g, " ");
      var text = String(textEl ? textEl.value : "").trim();
      var rating = Number(ratingEl ? ratingEl.value : 5);
      if (author.length < 2) {
        WV.toast("Please enter your name (at least 2 characters).");
        if (authorEl) authorEl.focus();
        return;
      }
      if (text.length < 3) {
        WV.toast("Please share a few words about your experience.");
        if (textEl) textEl.focus();
        return;
      }
      var btn = form.querySelector('button[type="submit"]');
      if (btn && btn.disabled) return;
      var original = btn ? btn.textContent : "";
      if (btn) { btn.disabled = true; btn.textContent = "Posting…"; btn.classList.add("opacity-60"); }
      WV.api("/api/products/" + encodeURIComponent(slug) + "/reviews", {
        method: "POST",
        body: { author: author, rating: rating, title: "", text: text }
      }).then(function (r) {
        if (btn) { btn.disabled = false; btn.textContent = original; btn.classList.remove("opacity-60"); }
        if (!r.ok || !r.data || !r.data.ok) {
          WV.toast((r.data && r.data.message) || "Couldn't post your review. Please try again.");
          return;
        }
        if (r.data.review) reviewsData.unshift(r.data.review);
        if (r.data.product) {
          product = Object.assign({}, product || {}, r.data.product);
          WV.rememberProduct(product);
        }
        paintReviews();
        updateRatingUI();
        form.reset();
        WV.toast(r.data.message || "Thanks! Your review is now live.");
      });
    });
  }

  function handlePincode(e) {
    e.preventDefault();
    var input = $("#pincode-input");
    var res = $("#pincode-result");
    if (!res) return;
    var pin = String(input ? input.value : "").replace(/\D/g, "").slice(0, 6);
    if (input) input.value = pin;
    if (!/^[1-9][0-9]{5}$/.test(pin)) {
      res.hidden = false;
      res.className = "flex items-center gap-1.5 font-body text-body-md text-error";
      res.innerHTML = '<span class="material-symbols-outlined text-title-md" aria-hidden="true">error</span><span>Please enter a valid 6-digit Indian pincode.</span>';
      if (input) input.focus();
      return;
    }
    res.hidden = false;
    res.className = "flex items-center gap-1.5 font-body text-body-md text-success";
    res.innerHTML = '<span class="material-symbols-outlined text-title-md" aria-hidden="true">check</span><span>Delivery by ' + esc(deliveryLabel()) + " to " + esc(pin) + " • Free Express Shipping</span>";
    WV.toast("Delivery available at " + pin + " — free express shipping.");
  }

  function bind() {
    var addBtn = $("#add-to-cart-btn");
    if (addBtn) {
      addBtn.addEventListener("click", function () {
        if (outOfStock) { WV.toast("This timepiece is currently out of stock."); return; }
        WV.addToCart(slug, qty);
      });
    }

    var buyBtn = $("#buy-now-btn");
    if (buyBtn) {
      buyBtn.addEventListener("click", function (e) {
        e.preventDefault();
        if (outOfStock) { WV.toast("This timepiece is currently out of stock."); return; }
        if (buying) return;
        buying = true;
        WV.addToCart(slug, qty).then(function (ok) {
          buying = false;
          if (ok) window.location.href = "/checkout?view=checkout";
        });
      });
    }

    var heroWish = $("#hero-wishlist-btn");
    if (heroWish) heroWish.addEventListener("click", function () { WV.toggleWishlist(slug); });
    var bbWish = $("#buybox-wishlist-btn");
    if (bbWish) bbWish.addEventListener("click", function () { WV.toggleWishlist(slug); });

    var qtyDec = $("#qty-dec");
    if (qtyDec) qtyDec.addEventListener("click", function () { setQty(qty - 1); });
    var qtyInc = $("#qty-inc");
    if (qtyInc) {
      qtyInc.addEventListener("click", function () {
        if (outOfStock) return;
        if (qty >= maxQty) {
          WV.toast(qty >= 10 ? "You can add up to 10 units of this watch." : "Only " + maxQty + " unit" + (maxQty === 1 ? "" : "s") + " available in stock.");
          return;
        }
        setQty(qty + 1);
      });
    }

    var shareBtn = $("#share-btn");
    if (shareBtn) shareBtn.addEventListener("click", shareProduct);

    // Gallery thumbnails + dots (delegated)
    document.addEventListener("click", function (e) {
      var t = e.target;
      if (!t || !t.closest) return;
      var thumb = t.closest("[data-thumb-idx]");
      if (thumb) { setGalleryIndex(Number(thumb.getAttribute("data-thumb-idx")) || 0); return; }
      var dot = t.closest("[data-dot-idx]");
      if (dot) { setGalleryIndex(Number(dot.getAttribute("data-dot-idx")) || 0); return; }
    });

    // Tabs
    $$(".pdp-tab").forEach(function (tab) {
      tab.addEventListener("click", function () { activateTab(tab.getAttribute("data-tab")); });
    });
    var jump = $("#jump-reviews-btn");
    if (jump) {
      jump.addEventListener("click", function () {
        activateTab("reviews");
        var details = $("#details-section");
        if (details) details.scrollIntoView({ behavior: "smooth", block: "start" });
      });
    }

    bindReviewForm();

    var pinForm = $("#pincode-form");
    if (pinForm) pinForm.addEventListener("submit", handlePincode);
    var pinInput = $("#pincode-input");
    if (pinInput) {
      pinInput.addEventListener("input", function () {
        pinInput.value = String(pinInput.value || "").replace(/\D/g, "").slice(0, 6);
      });
    }

    // Utility modal triggers
    var zoomBtn = $("#zoom-img-btn");
    if (zoomBtn) zoomBtn.addEventListener("click", openZoomModal);
    var spinBtn = $("#open-360-btn");
    if (spinBtn) spinBtn.addEventListener("click", openSpinModal);
    var videoBtn = $("#open-video-btn");
    if (videoBtn) videoBtn.addEventListener("click", openVideoModal);
    var emiBtn = $("#emi-modal-btn");
    if (emiBtn) emiBtn.addEventListener("click", openEmiModal);

    var closeBtn = $("#close-utility-modal");
    if (closeBtn) closeBtn.addEventListener("click", closeUtilityModal);
    var backdrop = $("#utility-modal-backdrop");
    if (backdrop) {
      backdrop.addEventListener("click", function (e) {
        if (e.target === backdrop) closeUtilityModal();
      });
    }
  }

  // -------------------------------------------------------------------------
  // Data load
  // -------------------------------------------------------------------------
  function loadDetail() {
    if (!slug) return;
    WV.api("/api/products/" + encodeURIComponent(slug)).then(function (r) {
      if (!r.ok || !r.data || !r.data.product) {
        if (!product) WV.toast((r.data && r.data.message) || "We couldn't load this timepiece right now.");
        return;
      }
      hydrate(r.data.product);
      reviewsData = Array.isArray(r.data.reviews) ? r.data.reviews : [];
      paintReviews();
      renderRelated(r.data.related || []);
    });
  }

  function pathSlug() {
    var parts = window.location.pathname.split("/").filter(Boolean);
    if (parts.length >= 2 && parts[0] === "watches") return decodeURIComponent(parts[1]);
    return "";
  }

  function init() {
    if (!document.getElementById("product-title")) return;
    if (!slug) slug = pathSlug();
    if (!slug) return;

    bind();
    if (product) hydrate(product);

    WV.on("wishlist:updated", updateWishlistUI);
    WV.on("escape", closeUtilityModal);

    WV.ready.then(function () {
      updateWishlistUI();
      loadDetail();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
