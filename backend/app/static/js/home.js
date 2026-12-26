/* WatchVerse home page: hero carousel + interactive customer favourites grid. */
(function () {
  "use strict";

  var WV = window.WV;
  if (!WV) return;

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(v) { return WV.esc(v); }
  function inr(n) { return WV.formatINR(n); }

  var state = {
    hero: [],
    heroIndex: 0,
    filter: null,
    sort: "featured"
  };
  var gridSeq = 0;
  var DEFAULT_SUBTITLE = "Bestsellers chosen for craftsmanship, presence and value.";

  // Filter definitions: every filter maps onto /api/products query params.
  var NAV_FILTERS = {
    all: null,
    Men: { nav: "Men", label: "Men", params: { gender: "Men" } },
    Women: { nav: "Women", label: "Women", params: { gender: "Women" } },
    Premium: { nav: "Premium", label: "Premium", params: { tag: "Premium" } },
    Smart: { nav: "Smart", label: "Smart Watches", params: { category: "Smart" } },
    Under5000: { nav: "Under5000", label: "Under ₹5,000", params: { max_price: 5000 } },
    Sale: { nav: "Sale", label: "On Sale", params: { tag: "Sale" } }
  };
  var CAT_FILTERS = {
    Automatic: { cat: "Automatic", label: "Automatic Watches", params: { category: "Automatic" } },
    Chronograph: { cat: "Chronograph", label: "Chronographs", params: { category: "Chronograph" } },
    Quartz: { cat: "Quartz", label: "Quartz Watches", params: { category: "Quartz" } },
    Smart: { cat: "Smart", label: "Smart Watches", params: { category: "Smart" } },
    Dress: { cat: "Dress", label: "Dress Watches", params: { tag: "Dress" } },
    Gold: { cat: "Gold", label: "Gold Watches", params: { tag: "Gold" } }
  };
  var PRICE_FILTERS = {
    under5k: { price: "under5k", label: "Under ₹5,000", params: { max_price: 5000 } },
    "5kto15k": { price: "5kto15k", label: "₹5,001 – ₹15,000", params: { min_price: 5001, max_price: 15000 } },
    "15kto30k": { price: "15kto30k", label: "₹15,001 – ₹30,000", params: { min_price: 15001, max_price: 30000 } },
    above30k: { price: "above30k", label: "Above ₹30,000", params: { min_price: 30001 } }
  };

  var HERO_EYEBROWS = [
    "— THE FLAGSHIP COLLECTION 2026",
    "— THE GOLD STANDARD EDITION",
    "— THE CLASSIC HERITAGE EDIT"
  ];

  // -------------------------------------------------------------------------
  // Product card (home grid)
  // -------------------------------------------------------------------------
  function productCardHTML(p) {
    var slug = p.slug;
    var saved = WV.isSaved(slug);
    var badge = p.badge
      ? '<span class="px-2.5 py-0.5 rounded-sm bg-secondary-container text-on-secondary-container font-label text-label-sm uppercase">' + esc(p.badge) + "</span>"
      : "<span></span>";
    var specs = p.specs || [p.gender, p.movement].filter(Boolean).join(" • ");
    var rating = Number(p.rating || 0).toFixed(1);
    var reviewsCount = Number(p.reviews_count || 0).toLocaleString("en-IN");
    return (
      '<article class="bg-surface-card border border-outline-variant rounded-md p-gutter-md flex flex-col justify-between gap-gutter-md hover:border-primary transition-colors duration-state-change h-full">' +
        "<div>" +
          '<div class="flex items-center justify-between gap-2 mb-2">' +
            badge +
            '<button type="button" data-toggle-wish="' + esc(slug) + '" aria-label="Toggle wishlist for ' + esc(p.name) + '" aria-pressed="' + (saved ? "true" : "false") + '" class="w-8 h-8 rounded-full border border-outline-variant flex items-center justify-center hover:bg-surface-container transition-colors duration-state-change">' +
              '<span class="material-symbols-outlined text-title-md ' + (saved ? "text-error" : "text-on-surface-variant") + '"' + (saved ? ' style="font-variation-settings: \'FILL\' 1;"' : "") + ">" + (saved ? "favorite" : "favorite_border") + "</span>" +
            "</button>" +
          "</div>" +
          '<button type="button" data-open-qv="' + esc(slug) + '" aria-label="Quick view ' + esc(p.name) + '" class="w-full h-48 bg-surface-container-low rounded-sm overflow-hidden mb-3 block">' +
            '<img src="' + esc(p.image) + '" alt="' + esc(p.name) + '" loading="lazy" class="w-full h-full object-cover hover:scale-105 transition-transform duration-surface-enter">' +
          "</button>" +
          '<button type="button" data-open-qv="' + esc(slug) + '" class="block text-left w-full">' +
            '<span class="font-label text-label-sm text-secondary uppercase tracking-wider">' + esc(p.brand || "") + "</span>" +
            '<span class="block font-title text-title-md text-primary hover:text-secondary transition-colors duration-state-change">' + esc(p.name) + "</span>" +
          "</button>" +
          '<p class="font-body text-body-md text-on-surface-variant mt-0.5">' + esc(specs) + "</p>" +
          '<div class="flex items-center gap-1.5 mt-2">' +
            '<span class="material-symbols-outlined text-title-md text-accent-gold" style="font-variation-settings: \'FILL\' 1;" aria-hidden="true">star</span>' +
            '<span class="font-label text-label-sm text-primary tabular-nums">' + rating + "</span>" +
            '<span class="font-body text-label-sm text-on-surface-variant tabular-nums">(' + reviewsCount + ")</span>" +
          "</div>" +
        "</div>" +
        '<div class="flex flex-col gap-3 pt-2 border-t border-outline-variant">' +
          '<div class="flex flex-wrap items-baseline gap-2">' +
            '<span class="font-title text-title-md text-primary tabular-nums">' + inr(p.price) + "</span>" +
            '<span class="font-body text-body-md text-on-surface-variant line-through tabular-nums">' + inr(p.mrp) + "</span>" +
            '<span class="px-2 py-0.5 rounded-sm bg-success-container text-on-success-container font-label text-label-sm">' + esc(p.discount || (p.discount_pct + "% OFF")) + "</span>" +
          "</div>" +
          '<button type="button" data-add-cart="' + esc(slug) + '" class="w-full py-2.5 px-gutter-md rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-on-surface-variant transition-colors duration-state-change">Add to Cart</button>' +
        "</div>" +
      "</article>"
    );
  }

  // -------------------------------------------------------------------------
  // Hero carousel
  // -------------------------------------------------------------------------
  function pad2(n) { return (n < 10 ? "0" : "") + n; }

  function renderHero() {
    var slides = state.hero;
    if (!slides.length) return;
    var idx = ((state.heroIndex % slides.length) + slides.length) % slides.length;
    state.heroIndex = idx;
    var p = slides[idx];
    var set = function (id, text) { var el = document.getElementById(id); if (el) el.textContent = text; };
    set("hero-eyebrow", HERO_EYEBROWS[idx % HERO_EYEBROWS.length]);
    set("hero-title", p.name);
    set("hero-desc", p.desc || p.description || p.subtitle || "");
    var img = document.getElementById("hero-img");
    if (img) { img.src = p.image; img.alt = p.name; }
    set("hero-model", String(p.name || "").toUpperCase());
    set("hero-movement", String(p.movement || p.category || "").toUpperCase());
    set("hero-price", inr(p.price) + " onwards");
    set("hero-slide-counter", pad2(idx + 1) + " / " + pad2(slides.length));
  }

  function stepHero(delta) {
    if (!state.hero.length) return;
    state.heroIndex = (state.heroIndex + delta + state.hero.length) % state.hero.length;
    renderHero();
  }

  function loadHero() {
    return WV.api("/api/products?featured=true&limit=3&sort=featured").then(function (r) {
      var items = (r.ok && r.data && r.data.items) || [];
      if (!items.length) return;
      state.hero = items;
      WV.rememberProducts(items);
      state.heroIndex = 0;
      renderHero();
    });
  }

  // -------------------------------------------------------------------------
  // Filtered grid
  // -------------------------------------------------------------------------
  function currentFilter() { return state.filter; }

  function updateFilterUI() {
    var filter = state.filter;

    // Nav tabs
    $$("[data-nav-filter]").forEach(function (btn) {
      var val = btn.getAttribute("data-nav-filter");
      var active = (val === "all" && !filter) || (filter && filter.nav === val);
      paintTab(btn, active, val === "Sale");
    });

    // Category tiles
    $$("[data-cat-filter]").forEach(function (btn) {
      var val = btn.getAttribute("data-cat-filter");
      var active = !!(filter && filter.cat === val);
      btn.classList.toggle("border-primary", active);
      btn.classList.toggle("ring-1", active);
      btn.classList.toggle("ring-accent-gold", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });

    // Price tiles
    $$("[data-price-filter]").forEach(function (btn) {
      var val = btn.getAttribute("data-price-filter");
      var active = !!(filter && filter.price === val);
      btn.classList.toggle("border-primary", active);
      btn.classList.toggle("ring-1", active);
      btn.classList.toggle("ring-accent-gold", active);
      btn.setAttribute("aria-pressed", active ? "true" : "false");
    });

    var bar = document.getElementById("active-filter-bar");
    var label = document.getElementById("active-filter-label");
    if (bar && label) {
      if (filter) {
        label.textContent = filter.label;
        bar.hidden = false;
      } else {
        bar.hidden = true;
        label.textContent = "";
      }
    }
  }

  function paintTab(btn, active, isSale) {
    btn.classList.toggle("text-primary", active || !isSale);
    btn.classList.toggle("border-primary", active);
    btn.classList.toggle("border-transparent", !active);
    if (isSale) {
      btn.classList.toggle("text-error", !active);
      btn.classList.toggle("hover:text-primary", !active);
    } else {
      btn.classList.toggle("text-on-surface-variant", !active);
      btn.classList.toggle("hover:text-primary", !active);
    }
    btn.setAttribute("aria-pressed", active ? "true" : "false");
  }

  function fetchGrid() {
    var grid = document.getElementById("product-grid");
    if (!grid) return;
    var seq = ++gridSeq;
    var filter = currentFilter();
    var qs = ["limit=100", "sort=" + encodeURIComponent(state.sort)];
    if (filter && filter.params) {
      Object.keys(filter.params).forEach(function (key) {
        qs.push(encodeURIComponent(key) + "=" + encodeURIComponent(filter.params[key]));
      });
    }
    grid.classList.add("wv-loading");
    WV.api("/api/products?" + qs.join("&")).then(function (r) {
      if (seq !== gridSeq) return;
      grid.classList.remove("wv-loading");
      var empty = document.getElementById("empty-catalog-state");
      var subtitle = document.getElementById("catalog-subtitle");
      if (!r.ok || !r.data) {
        grid.innerHTML = "";
        grid.hidden = true;
        if (empty) empty.hidden = false;
        if (subtitle) subtitle.textContent = "We couldn't load the collection just now. Please try again.";
        updateFilterUI();
        return;
      }
      var items = r.data.items || [];
      var total = typeof r.data.total === "number" ? r.data.total : items.length;
      WV.rememberProducts(items);
      if (!items.length) {
        grid.innerHTML = "";
        grid.hidden = true;
        if (empty) empty.hidden = false;
        if (subtitle) {
          subtitle.textContent = filter
            ? "No timepieces match " + filter.label + " right now."
            : DEFAULT_SUBTITLE;
        }
      } else {
        grid.hidden = false;
        if (empty) empty.hidden = true;
        grid.innerHTML = items.map(productCardHTML).join("");
        if (subtitle) {
          subtitle.textContent = filter
            ? "Showing " + total + " timepiece" + (total === 1 ? "" : "s") + " in " + filter.label + "."
            : DEFAULT_SUBTITLE;
        }
      }
      updateFilterUI();
    });
  }

  function setFilter(filter, scroll) {
    state.filter = filter || null;
    fetchGrid();
    if (scroll) {
      var catalog = document.getElementById("catalog");
      if (catalog) catalog.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }

  function filterForHero() {
    if (!state.hero.length) return null;
    var p = state.hero[state.heroIndex % state.hero.length];
    if (CAT_FILTERS[p.category]) {
      var f = CAT_FILTERS[p.category];
      return { cat: f.cat, label: f.label, params: { category: f.params.category } };
    }
    return null;
  }

  // -------------------------------------------------------------------------
  // Wiring
  // -------------------------------------------------------------------------
  function bind() {
    document.addEventListener("click", function (e) {
      var t = e.target;
      if (!t || !t.closest) return;

      var navBtn = t.closest("[data-nav-filter]");
      if (navBtn) {
        var navVal = navBtn.getAttribute("data-nav-filter");
        if (navVal === "all") {
          setFilter(null, true);
        } else if (NAV_FILTERS[navVal]) {
          var nf = NAV_FILTERS[navVal];
          setFilter({ nav: nf.nav, label: nf.label, params: Object.assign({}, nf.params) }, true);
        }
        return;
      }

      var catBtn = t.closest("[data-cat-filter]");
      if (catBtn) {
        var catVal = catBtn.getAttribute("data-cat-filter");
        if (CAT_FILTERS[catVal]) {
          var cf = CAT_FILTERS[catVal];
          setFilter({ cat: cf.cat, label: cf.label, params: Object.assign({}, cf.params) }, true);
        }
        return;
      }

      var priceBtn = t.closest("[data-price-filter]");
      if (priceBtn) {
        var priceVal = priceBtn.getAttribute("data-price-filter");
        if (PRICE_FILTERS[priceVal]) {
          var pf = PRICE_FILTERS[priceVal];
          setFilter({ price: pf.price, label: pf.label, params: Object.assign({}, pf.params) }, true);
        }
        return;
      }
    });

    var sortSel = document.getElementById("sort-select");
    if (sortSel) {
      sortSel.value = state.sort;
      sortSel.addEventListener("change", function () {
        state.sort = sortSel.value || "featured";
        fetchGrid();
      });
    }

    var prev = document.getElementById("hero-prev-btn");
    if (prev) prev.addEventListener("click", function () { stepHero(-1); });
    var next = document.getElementById("hero-next-btn");
    if (next) next.addEventListener("click", function () { stepHero(1); });

    var heroShop = document.getElementById("hero-shop-btn");
    if (heroShop) {
      heroShop.addEventListener("click", function () {
        var heroFilter = filterForHero();
        if (heroFilter) setFilter(heroFilter, true);
        else {
          var catalog = document.getElementById("catalog");
          if (catalog) catalog.scrollIntoView({ behavior: "smooth", block: "start" });
        }
      });
    }

    var heroQV = document.getElementById("hero-quick-view-btn");
    if (heroQV) {
      heroQV.addEventListener("click", function () {
        if (!state.hero.length) return;
        var p = state.hero[state.heroIndex % state.hero.length];
        WV.rememberProduct(p);
        WV.openQuickView(p);
      });
    }

    var clearChip = document.getElementById("clear-filter-chip");
    if (clearChip) clearChip.addEventListener("click", function () { setFilter(null, false); });

    var emptyReset = document.getElementById("empty-reset-btn");
    if (emptyReset) emptyReset.addEventListener("click", function () { setFilter(null, false); });

    var viewAllCats = document.getElementById("view-all-cats-btn");
    if (viewAllCats) viewAllCats.addEventListener("click", function () { window.location.href = "/watches"; });

    var resetBtn = document.getElementById("reset-filters-btn");
    if (resetBtn) resetBtn.addEventListener("click", function () { window.location.href = "/watches"; });
  }

  function init() {
    // 404 (and any page without the home catalog) simply skips setup.
    if (!document.getElementById("product-grid")) return;
    bind();
    Promise.resolve(WV.ready).then(function () {
      updateFilterUI();
      loadHero();
      fetchGrid();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
