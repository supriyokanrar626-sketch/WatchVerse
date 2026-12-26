/* WatchVerse collection page: URL-synced filters, sorting, pagination and view modes. */
(function () {
  "use strict";

  var WV = window.WV;
  if (!WV) return;

  var PAGE_SIZE = 12;
  var MAX_PRICE = 400000;
  var GENDERS = ["Men", "Women", "Unisex"];
  var OCCASIONS = ["Formal", "Casual", "Sports", "Wedding", "Everyday"];
  var CATEGORIES = ["Automatic", "Chronograph", "Quartz", "Smart"];
  var SORTS = ["featured", "popularity", "rating", "price-asc", "price-desc", "discount", "newest"];
  var PRICE_KEYS = ["0-25000", "25000-50000", "50000-150000", "150000-999999"];
  var PRICE_LABELS = {
    "0-25000": "Under ₹25,000",
    "25000-50000": "₹25,000 – ₹50,000",
    "50000-150000": "₹50,000 – ₹1,50,000",
    "150000-999999": "Above ₹1,50,000"
  };

  function $(sel, root) { return (root || document).querySelector(sel); }
  function $$(sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); }
  function esc(v) { return WV.esc(v); }
  function inr(n) { return WV.formatINR(n); }

  function csv(value) {
    return String(value || "").split(",").map(function (s) { return s.trim(); }).filter(Boolean);
  }
  function canonical(value, options) {
    var low = String(value || "").trim().toLowerCase();
    for (var i = 0; i < options.length; i++) {
      if (options[i].toLowerCase() === low) return options[i];
    }
    return null;
  }

  var state = {
    q: "",
    brands: [],
    genders: [],
    occasions: [],
    price_ranges: [],
    category: "",
    tag: "",
    min_price: null,
    max_price: MAX_PRICE,
    sort: "featured",
    view: "grid",
    page: 1,
    limitAll: false
  };

  var facetsRendered = false;
  var facetsData = null;
  var lastData = null;
  var requestSeq = 0;
  var debounceTimer = null;

  // -------------------------------------------------------------------------
  // URL <-> state
  // -------------------------------------------------------------------------
  function parseURL() {
    var sp = new URLSearchParams(window.location.search);
    state.q = (sp.get("q") || "").trim();

    state.brands = csv(sp.get("brands") || sp.get("brand"));

    state.genders = csv(sp.get("gender") || sp.get("genders"))
      .map(function (g) { return canonical(g, GENDERS); })
      .filter(Boolean);

    state.occasions = csv(sp.get("occasion") || sp.get("occasions"))
      .map(function (o) { return canonical(o, OCCASIONS); })
      .filter(Boolean);

    state.price_ranges = csv(sp.get("price_ranges")).filter(function (k) {
      return PRICE_KEYS.indexOf(k) !== -1;
    });

    var cat = sp.get("category") || sp.get("cat") || "";
    state.category = cat && cat !== "all" ? (canonical(cat, CATEGORIES) || cat) : "";
    state.tag = (sp.get("tag") || "").trim();

    var minp = parseInt(sp.get("min_price") || "", 10);
    state.min_price = isFinite(minp) && minp >= 0 ? minp : null;
    var maxp = parseInt(sp.get("max_price") || "", 10);
    state.max_price = isFinite(maxp) && maxp > 0 && maxp < MAX_PRICE ? maxp : MAX_PRICE;

    var sort = (sp.get("sort") || "").toLowerCase();
    state.sort = SORTS.indexOf(sort) !== -1 ? sort : "featured";

    state.view = (sp.get("view") || "").toLowerCase() === "list" ? "list" : "grid";

    var page = parseInt(sp.get("page") || "1", 10);
    state.page = isFinite(page) && page > 0 ? page : 1;
  }

  function syncURL() {
    var p = new URLSearchParams();
    if (state.q) p.set("q", state.q);
    if (state.brands.length) p.set("brands", state.brands.join(","));
    if (state.genders.length) p.set("gender", state.genders.join(","));
    if (state.occasions.length) p.set("occasion", state.occasions.join(","));
    if (state.price_ranges.length) p.set("price_ranges", state.price_ranges.join(","));
    if (state.category) p.set("category", state.category);
    if (state.tag) p.set("tag", state.tag);
    if (state.min_price != null) p.set("min_price", String(state.min_price));
    if (state.max_price !== MAX_PRICE) p.set("max_price", String(state.max_price));
    if (state.sort !== "featured") p.set("sort", state.sort);
    if (state.view === "list") p.set("view", "list");
    if (state.page > 1) p.set("page", String(state.page));
    var qs = p.toString();
    try {
      window.history.replaceState(null, "", window.location.pathname + (qs ? "?" + qs : ""));
    } catch (e) { /* file:// or sandboxed history */ }
  }

  // -------------------------------------------------------------------------
  // API params
  // -------------------------------------------------------------------------
  function buildParams(limit, offset) {
    var p = { limit: limit, offset: offset, sort: state.sort };
    if (state.q) p.q = state.q;
    if (state.brands.length) p.brands = state.brands.join(",");
    if (state.genders.length) p.gender = state.genders.join(",");
    if (state.occasions.length) p.occasions = state.occasions.join(",");
    if (state.price_ranges.length) p.price_ranges = state.price_ranges.join(",");
    if (state.category) p.category = state.category;
    if (state.tag) p.tag = state.tag;
    if (state.min_price != null) p.min_price = state.min_price;
    if (state.max_price !== MAX_PRICE) p.max_price = state.max_price;
    return p;
  }

  function toQuery(obj) {
    return Object.keys(obj).map(function (k) {
      return encodeURIComponent(k) + "=" + encodeURIComponent(obj[k]);
    }).join("&");
  }

  // -------------------------------------------------------------------------
  // Cards
  // -------------------------------------------------------------------------
  function heartButton(p, extraClass) {
    var saved = WV.isSaved(p.slug);
    return (
      '<button type="button" data-toggle-wish="' + esc(p.slug) + '" aria-label="Toggle wishlist for ' + esc(p.name) + '" aria-pressed="' + (saved ? "true" : "false") + '" class="' + extraClass + '">' +
        '<span class="material-symbols-outlined text-title-md ' + (saved ? "text-error" : "text-on-surface-variant") + '"' + (saved ? ' style="font-variation-settings: \'FILL\' 1;"' : "") + ">" + (saved ? "favorite" : "favorite_border") + "</span>" +
      "</button>"
    );
  }

  function gridCardHTML(p) {
    var specs = p.specs || [p.gender, p.movement].filter(Boolean).join(" • ");
    return (
      '<article class="bg-surface-card border border-outline-variant rounded-md p-gutter-md flex flex-col justify-between gap-3 hover:border-primary transition-colors duration-state-change h-full">' +
        "<div>" +
          '<div class="flex items-center justify-between gap-2 mb-2">' +
            '<span class="px-2 py-0.5 rounded-sm bg-dark-banner text-on-dark-banner font-label text-label-sm tabular-nums">-' + Number(p.discount_pct || 0) + "%</span>" +
            heartButton(p, "w-8 h-8 rounded-full border border-outline-variant flex items-center justify-center hover:bg-surface-container transition-colors") +
          "</div>" +
          '<button type="button" data-open-qv="' + esc(p.slug) + '" aria-label="Quick view ' + esc(p.name) + '" class="w-full h-48 bg-surface-container-low rounded-sm overflow-hidden mb-3 block">' +
            '<img src="' + esc(p.image) + '" alt="' + esc(p.name) + '" loading="lazy" class="w-full h-full object-cover hover:scale-105 transition-transform duration-surface-enter">' +
          "</button>" +
          '<span class="font-label text-label-sm text-secondary uppercase tracking-wider">' + esc(p.brand_upper || p.brand || "") + "</span>" +
          '<button type="button" data-open-qv="' + esc(p.slug) + '" class="block text-left font-title text-title-md text-primary hover:text-secondary mt-0.5 transition-colors">' + esc(p.name) + "</button>" +
          '<p class="font-body text-body-md text-on-surface-variant mt-0.5">' + esc(specs) + "</p>" +
          '<div class="flex items-center gap-1 mt-2">' +
            '<span class="material-symbols-outlined text-title-md text-accent-gold" style="font-variation-settings: \'FILL\' 1;" aria-hidden="true">star</span>' +
            '<span class="font-label text-label-sm text-primary tabular-nums">' + Number(p.rating || 0).toFixed(1) + "</span>" +
            '<span class="font-body text-label-sm text-on-surface-variant tabular-nums">(' + Number(p.reviews_count || 0).toLocaleString("en-IN") + ")</span>" +
          "</div>" +
        "</div>" +
        '<div class="flex flex-col gap-2.5 pt-2 border-t border-outline-variant">' +
          '<div class="flex flex-wrap items-baseline gap-2">' +
            '<span class="font-title text-title-md text-primary tabular-nums">' + inr(p.price) + "</span>" +
            '<span class="font-body text-label-sm text-on-surface-variant line-through tabular-nums">' + inr(p.mrp) + "</span>" +
            '<span class="font-label text-label-sm text-success">(' + Number(p.discount_pct || 0) + "% off)</span>" +
          "</div>" +
          '<button type="button" data-add-cart="' + esc(p.slug) + '" class="w-full py-2.5 px-gutter-md rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-on-surface-variant transition-colors duration-state-change inline-flex items-center justify-center gap-1.5">' +
            '<span class="material-symbols-outlined text-title-md" aria-hidden="true">shopping_bag</span><span>Add to Cart</span>' +
          "</button>" +
        "</div>" +
      "</article>"
    );
  }

  function listCardHTML(p) {
    var specs = p.specs || [p.gender, p.movement].filter(Boolean).join(" • ");
    var desc = p.desc || p.description || "";
    return (
      '<article class="bg-surface-card border border-outline-variant rounded-md p-gutter-md flex flex-col sm:flex-row items-start sm:items-center gap-gutter-lg hover:border-primary transition-colors duration-state-change">' +
        '<button type="button" data-open-qv="' + esc(p.slug) + '" aria-label="Quick view ' + esc(p.name) + '" class="w-full sm:w-40 h-48 sm:h-40 bg-surface-container-low rounded-sm overflow-hidden shrink-0 relative block">' +
          '<span class="absolute top-2 left-2 z-10 px-2 py-0.5 rounded-sm bg-dark-banner text-on-dark-banner font-label text-label-sm tabular-nums">-' + Number(p.discount_pct || 0) + "%</span>" +
          '<img src="' + esc(p.image) + '" alt="' + esc(p.name) + '" loading="lazy" class="w-full h-full object-cover">' +
        "</button>" +
        '<div class="flex-1 min-w-0 w-full">' +
          '<span class="font-label text-label-sm text-secondary uppercase tracking-wider">' + esc(p.brand || "") + "</span>" +
          '<button type="button" data-open-qv="' + esc(p.slug) + '" class="block text-left font-headline text-headline-md text-primary hover:text-secondary mt-0.5">' + esc(p.name) + "</button>" +
          '<p class="font-body text-body-md text-on-surface-variant mt-1">' + esc(specs) + "</p>" +
          '<p class="font-body text-body-md text-on-surface mt-2 wv-clamp-2">' + esc(desc) + "</p>" +
          '<div class="flex items-center gap-1.5 mt-2">' +
            '<span class="material-symbols-outlined text-title-md text-accent-gold" style="font-variation-settings: \'FILL\' 1;" aria-hidden="true">star</span>' +
            '<span class="font-label text-label-sm text-primary tabular-nums">' + Number(p.rating || 0).toFixed(1) + "</span>" +
            '<span class="font-body text-label-sm text-on-surface-variant tabular-nums">(' + Number(p.reviews_count || 0).toLocaleString("en-IN") + " reviews)</span>" +
          "</div>" +
        "</div>" +
        '<div class="flex flex-col items-start sm:items-end gap-3 shrink-0 w-full sm:w-auto">' +
          '<div class="text-left sm:text-right">' +
            '<p class="font-title text-headline-md text-primary tabular-nums">' + inr(p.price) + "</p>" +
            '<p class="font-body text-label-sm text-on-surface-variant tabular-nums">' + inr(p.mrp) + ' <span class="text-success font-semibold">' + Number(p.discount_pct || 0) + "% off</span></p>" +
          "</div>" +
          '<div class="flex items-center gap-2">' +
            heartButton(p, "w-10 h-10 rounded-sm border border-outline-variant flex items-center justify-center hover:bg-surface-container") +
            '<button type="button" data-add-cart="' + esc(p.slug) + '" class="px-5 py-2.5 rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-on-surface-variant inline-flex items-center gap-1.5">' +
              '<span class="material-symbols-outlined text-title-md" aria-hidden="true">shopping_bag</span><span>Add to Cart</span>' +
            "</button>" +
          "</div>" +
        "</div>" +
      "</article>"
    );
  }

  // -------------------------------------------------------------------------
  // Sidebar filters + toolbar sync
  // -------------------------------------------------------------------------
  function renderFilters(facets) {
    if (!facets) return;
    facetsData = facets;

    // Canonicalise brand names from the URL against the live facet list.
    var brandNames = (facets.brands || []).map(function (b) { return b.name; });
    state.brands = state.brands.map(function (b) {
      return canonical(b, brandNames) || b;
    });

    var brandsEl = $("#brand-filter-list");
    if (brandsEl) {
      brandsEl.innerHTML = (facets.brands || []).map(function (b) {
        var checked = state.brands.some(function (x) { return x.toLowerCase() === b.name.toLowerCase(); });
        return (
          '<label class="flex items-center justify-between gap-2 cursor-pointer">' +
            '<span class="flex items-center gap-2"><input type="checkbox" value="' + esc(b.name) + '" class="filter-brand rounded-sm border-outline text-primary focus:ring-primary"' + (checked ? " checked" : "") + "> " + esc(b.name) + "</span>" +
            '<span class="font-mono text-mono-sm text-on-surface-variant tabular-nums">' + Number(b.count || 0) + "</span>" +
          "</label>"
        );
      }).join("");
    }

    var priceEl = $("#price-filter-list");
    if (priceEl) {
      priceEl.innerHTML = (facets.price_ranges || []).map(function (b) {
        var checked = state.price_ranges.indexOf(b.key) !== -1;
        return (
          '<label class="flex items-center justify-between gap-2 cursor-pointer">' +
            '<span class="flex items-center gap-2"><input type="checkbox" value="' + esc(b.key) + '" class="filter-price rounded-sm border-outline text-primary focus:ring-primary"' + (checked ? " checked" : "") + "> " + esc(b.label || PRICE_LABELS[b.key] || b.key) + "</span>" +
            '<span class="font-mono text-mono-sm text-on-surface-variant tabular-nums">' + Number(b.count || 0) + "</span>" +
          "</label>"
        );
      }).join("");
    }
    syncFilterControls();
  }

  function syncFilterControls() {
    $$(".filter-brand").forEach(function (el) {
      el.checked = state.brands.some(function (b) { return b.toLowerCase() === String(el.value).toLowerCase(); });
    });
    $$(".filter-price").forEach(function (el) {
      el.checked = state.price_ranges.indexOf(el.value) !== -1;
    });
    $$(".filter-occasion").forEach(function (el) {
      el.checked = state.occasions.indexOf(el.value) !== -1;
    });
    $$(".filter-gender").forEach(function (el) {
      el.checked = state.genders.indexOf(el.value) !== -1;
    });

    var catSel = $("#header-category-select");
    if (catSel) {
      var hasOption = $$("option", catSel).some(function (o) { return o.value === state.category; });
      catSel.value = state.category && hasOption ? state.category : "all";
    }

    var sortSel = $("#sort-select");
    if (sortSel) sortSel.value = state.sort;

    var searchIn = $("#search-input");
    if (searchIn && document.activeElement !== searchIn) searchIn.value = state.q;

    var slider = $("#max-price-slider");
    if (slider) {
      slider.min = "5000";
      slider.max = String(MAX_PRICE);
      slider.step = "5000";
      slider.value = String(Math.min(MAX_PRICE, Math.max(5000, state.max_price)));
    }
    var sliderLabel = $("#slider-max-label");
    if (sliderLabel) {
      sliderLabel.textContent = state.max_price >= MAX_PRICE
        ? "Up to " + inr(MAX_PRICE)
        : "Up to " + inr(state.max_price);
    }

    updateViewButtons();
  }

  function updateViewButtons() {
    var g = $("#view-grid-btn");
    var l = $("#view-list-btn");
    if (g) g.className = state.view === "grid" ? "p-2 bg-primary text-on-primary" : "p-2 text-on-surface-variant hover:text-primary";
    if (l) l.className = state.view === "list" ? "p-2 bg-primary text-on-primary" : "p-2 text-on-surface-variant hover:text-primary";
  }

  // -------------------------------------------------------------------------
  // Render
  // -------------------------------------------------------------------------
  function renderChips() {
    var row = $("#active-chips-row");
    if (!row) return;
    var chips = [];
    state.brands.forEach(function (b) { chips.push({ type: "brand", val: b, label: b }); });
    state.occasions.forEach(function (o) { chips.push({ type: "occasion", val: o, label: o }); });
    state.genders.forEach(function (g) { chips.push({ type: "gender", val: g, label: g }); });
    state.price_ranges.forEach(function (k) {
      chips.push({ type: "price", val: k, label: PRICE_LABELS[k] || (facetsData && (facetsData.price_ranges || []).filter(function (b) { return b.key === k; })[0] || {}).label || k });
    });
    if (state.category) chips.push({ type: "cat", val: state.category, label: state.category });
    if (state.tag) chips.push({ type: "tag", val: state.tag, label: state.tag });
    if (state.min_price != null) chips.push({ type: "min", val: String(state.min_price), label: "Min " + inr(state.min_price) });
    if (state.max_price !== MAX_PRICE) chips.push({ type: "max", val: String(state.max_price), label: "Up to " + inr(state.max_price) });
    if (state.q) chips.push({ type: "search", val: state.q, label: '"' + state.q + '"' });

    if (!chips.length) {
      row.hidden = true;
      row.innerHTML = "";
      return;
    }
    row.hidden = false;
    row.innerHTML = chips.map(function (c) {
      return (
        '<button type="button" data-rem-chip="' + esc(c.type + ":" + c.val) + '" class="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-surface-card border border-outline text-primary font-label text-label-sm hover:border-primary transition-colors">' +
          "<span>" + esc(c.label) + '</span><span class="material-symbols-outlined text-label-sm" aria-hidden="true">close</span>' +
        "</button>"
      );
    }).join("");
  }

  function renderGrid(items, total, limit, offset) {
    var grid = $("#collection-grid");
    var empty = $("#empty-state");
    var summary = $("#results-summary");
    if (!grid) return;
    var baseClass = "grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-gutter-md items-stretch";
    grid.className = baseClass + (state.view === "list" ? " is-list" : " is-grid");

    if (!items.length) {
      grid.innerHTML = "";
      grid.hidden = true;
      if (empty) empty.hidden = false;
      if (summary) summary.textContent = "Showing 0 watches";
      return;
    }
    grid.hidden = false;
    if (empty) empty.hidden = true;
    if (summary) {
      var from = offset + 1;
      var to = offset + items.length;
      summary.textContent = "Showing " + from + "–" + to + " of " + total + (total === 1 ? " watch" : " watches");
    }
    grid.innerHTML = items.map(function (p) {
      return state.view === "list" ? listCardHTML(p) : gridCardHTML(p);
    }).join("");
  }

  function renderPagination(totalPages) {
    var wrap = $("#pagination-controls");
    if (!wrap) return;
    var prevIcon = '<span class="material-symbols-outlined text-title-md">chevron_left</span>';
    var nextIcon = '<span class="material-symbols-outlined text-title-md">chevron_right</span>';
    if (totalPages <= 1) {
      wrap.hidden = true;
      wrap.innerHTML = "";
      return;
    }
    wrap.hidden = false;
    var html = "";
    html +=
      '<button type="button" data-page-go="' + (state.page - 1) + '"' + (state.page <= 1 ? " disabled" : "") +
      ' aria-label="Previous page" class="w-9 h-9 rounded-full border border-outline-variant bg-surface-card text-on-surface hover:border-primary flex items-center justify-center disabled:opacity-40 disabled:pointer-events-none">' + prevIcon + "</button>";
    for (var i = 1; i <= totalPages; i++) {
      var active = i === state.page;
      html +=
        '<button type="button" data-page="' + i + '" aria-label="Page ' + i + '" aria-current="' + (active ? "page" : "false") + '" class="page-btn w-9 h-9 rounded-full border ' +
        (active ? "bg-primary text-on-primary border-primary" : "bg-surface-card text-on-surface border-outline-variant hover:border-primary") +
        ' font-label text-label-lg tabular-nums flex items-center justify-center">' + i + "</button>";
    }
    html +=
      '<button type="button" id="next-page-btn" data-page-go="' + (state.page + 1) + '"' + (state.page >= totalPages ? " disabled" : "") +
      ' aria-label="Next page" class="w-9 h-9 rounded-full border border-outline-variant bg-surface-card text-on-surface hover:border-primary flex items-center justify-center disabled:opacity-40 disabled:pointer-events-none">' + nextIcon + "</button>";
    wrap.innerHTML = html;
  }

  function renderLoadMore(total) {
    var btn = $("#load-more-btn");
    var label = $("#load-more-label");
    if (!btn) return;
    var show = !state.limitAll && total > PAGE_SIZE;
    btn.hidden = !show;
    if (label) label.textContent = "Show All " + total + (total === 1 ? " Watch" : " Watches");
  }

  function renderLoadError() {
    var grid = $("#collection-grid");
    var empty = $("#empty-state");
    var summary = $("#results-summary");
    if (grid) {
      grid.hidden = false;
      grid.className = "grid grid-cols-1 gap-gutter-md";
      grid.innerHTML =
        '<div class="bg-surface-card border border-outline-variant rounded-md p-8 text-center flex flex-col items-center gap-3">' +
          '<span class="material-symbols-outlined text-display-lg text-on-surface-variant" aria-hidden="true">cloud_off</span>' +
          '<p class="font-body text-body-md text-on-surface-variant">We couldn’t load the collection right now. Please check your connection and try again.</p>' +
          '<button type="button" id="retry-load-btn" class="px-gutter-lg py-2.5 rounded-sm bg-primary text-on-primary font-label text-label-lg">Try Again</button>' +
        "</div>";
    }
    if (empty) empty.hidden = true;
    if (summary) summary.textContent = "Unable to load watches";
    var chips = $("#active-chips-row");
    if (chips) chips.hidden = true;
    ["#pagination-controls", "#load-more-btn"].forEach(function (sel) {
      var el = $(sel);
      if (el) el.hidden = true;
    });
  }

  // -------------------------------------------------------------------------
  // Loading
  // -------------------------------------------------------------------------
  function load() {
    var grid = $("#collection-grid");
    if (!grid) return;
    syncURL();
    syncFilterControls();
    var seq = ++requestSeq;
    var limit = state.limitAll ? 100 : PAGE_SIZE;
    var offset = state.limitAll ? 0 : (state.page - 1) * PAGE_SIZE;
    grid.classList.add("wv-loading");

    WV.api("/api/products?" + toQuery(buildParams(limit, offset))).then(function (r) {
      if (seq !== requestSeq) return;
      grid.classList.remove("wv-loading");
      if (!r.ok || !r.data || !Array.isArray(r.data.items)) {
        lastData = null;
        facetsRendered = false;
        renderLoadError();
        return;
      }
      var data = r.data;
      var total = Number(data.total || 0);
      if (!facetsRendered && data.facets) {
        facetsRendered = true;
        renderFilters(data.facets);
      }
      var totalPages = Math.max(1, Math.ceil(total / limit));
      if (state.page > totalPages && total > 0) {
        state.page = totalPages;
        load();
        return;
      }
      lastData = {
        items: data.items || [],
        total: total,
        limit: limit,
        offset: offset
      };
      WV.rememberProducts(lastData.items);
      renderGrid(lastData.items, total, limit, offset);
      renderPagination(totalPages);
      renderLoadMore(total);
      renderChips();
      syncFilterControls();
    });
  }

  function debouncedLoad(ms) {
    clearTimeout(debounceTimer);
    debounceTimer = setTimeout(function () { load(); }, ms || 220);
  }

  function scrollToTop() {
    var grid = $("#collection-grid");
    if (grid) grid.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function goToPage(page) {
    if (!isFinite(page) || page < 1) return;
    if (lastData) {
      var totalPages = Math.max(1, Math.ceil(lastData.total / lastData.limit));
      if (page > totalPages) return;
    }
    if (page === state.page) return;
    state.page = page;
    load();
    scrollToTop();
  }

  // -------------------------------------------------------------------------
  // Reset helpers
  // -------------------------------------------------------------------------
  function resetFilters(includeSort) {
    state.q = "";
    state.brands = [];
    state.genders = [];
    state.occasions = [];
    state.price_ranges = [];
    state.category = "";
    state.tag = "";
    state.min_price = null;
    state.max_price = MAX_PRICE;
    if (includeSort) state.sort = "featured";
    state.page = 1;
    state.limitAll = false;
    var searchIn = $("#search-input");
    if (searchIn) searchIn.value = "";
  }

  function clearAll() {
    resetFilters(true);
    load();
  }

  function applyView(view) {
    state.view = view === "list" ? "list" : "grid";
    syncURL();
    syncFilterControls();
    if (lastData) {
      renderGrid(lastData.items, lastData.total, lastData.limit, lastData.offset);
    } else {
      load();
    }
  }

  // -------------------------------------------------------------------------
  // Wiring
  // -------------------------------------------------------------------------
  function bind() {
    // Filter checkboxes
    document.addEventListener("change", function (e) {
      var el = e.target;
      if (!el || !el.classList) return;
      if (el.classList.contains("filter-brand")) {
        state.brands = $$(".filter-brand:checked").map(function (c) { return c.value; });
        state.page = 1; state.limitAll = false; load();
      } else if (el.classList.contains("filter-price")) {
        state.price_ranges = $$(".filter-price:checked").map(function (c) { return c.value; });
        state.page = 1; state.limitAll = false; load();
      } else if (el.classList.contains("filter-occasion")) {
        state.occasions = $$(".filter-occasion:checked").map(function (c) { return c.value; });
        state.page = 1; state.limitAll = false; load();
      } else if (el.classList.contains("filter-gender")) {
        state.genders = $$(".filter-gender:checked").map(function (c) { return c.value; });
        state.page = 1; state.limitAll = false; load();
      }
    });

    var slider = $("#max-price-slider");
    if (slider) {
      slider.addEventListener("input", function () {
        var v = Number(slider.value) || MAX_PRICE;
        state.max_price = v >= MAX_PRICE ? MAX_PRICE : v;
        var label = $("#slider-max-label");
        if (label) {
          label.textContent = state.max_price >= MAX_PRICE
            ? "Up to " + inr(MAX_PRICE)
            : "Up to " + inr(state.max_price);
        }
        state.page = 1;
        state.limitAll = false;
        syncURL();
        debouncedLoad(200);
      });
    }

    var searchForm = $("#search-form");
    var searchIn = $("#search-input");
    if (searchIn) {
      searchIn.addEventListener("input", function () {
        var v = searchIn.value.trim();
        if (v === state.q) return;
        state.q = v;
        state.page = 1;
        state.limitAll = false;
        syncURL();
        debouncedLoad(260);
      });
    }
    if (searchForm) {
      searchForm.addEventListener("submit", function (e) {
        e.preventDefault();
        clearTimeout(debounceTimer);
        state.q = searchIn ? searchIn.value.trim() : "";
        state.page = 1;
        state.limitAll = false;
        load();
      });
    }

    var catSel = $("#header-category-select");
    if (catSel) {
      catSel.addEventListener("change", function () {
        state.category = catSel.value === "all" ? "" : catSel.value;
        state.page = 1;
        state.limitAll = false;
        load();
      });
    }

    var sortSel = $("#sort-select");
    if (sortSel) {
      sortSel.addEventListener("change", function () {
        state.sort = SORTS.indexOf(sortSel.value) !== -1 ? sortSel.value : "featured";
        state.page = 1;
        state.limitAll = false;
        load();
      });
    }

    var gridBtn = $("#view-grid-btn");
    if (gridBtn) gridBtn.addEventListener("click", function () { applyView("grid"); });
    var listBtn = $("#view-list-btn");
    if (listBtn) listBtn.addEventListener("click", function () { applyView("list"); });

    var loadMore = $("#load-more-btn");
    if (loadMore) {
      loadMore.addEventListener("click", function () {
        state.limitAll = true;
        state.page = 1;
        load();
      });
    }

    var clearBtn = $("#clear-all-filters-btn");
    if (clearBtn) clearBtn.addEventListener("click", clearAll);
    var emptyClear = $("#empty-clear-btn");
    if (emptyClear) emptyClear.addEventListener("click", clearAll);

    // Delegated clicks (chips, pagination, quick nav, retry)
    document.addEventListener("click", function (e) {
      var t = e.target;
      if (!t || !t.closest) return;

      var retry = t.closest("#retry-load-btn");
      if (retry) { facetsRendered = false; load(); return; }

      var rem = t.closest("[data-rem-chip]");
      if (rem) {
        var raw = rem.getAttribute("data-rem-chip") || "";
        var idx = raw.indexOf(":");
        var type = idx === -1 ? raw : raw.slice(0, idx);
        var val = idx === -1 ? "" : raw.slice(idx + 1);
        removeChip(type, val);
        return;
      }

      var pageBtn = t.closest("[data-page], [data-page-go]");
      if (pageBtn) {
        if (pageBtn.disabled) return;
        var target = pageBtn.hasAttribute("data-page") ? pageBtn.getAttribute("data-page") : pageBtn.getAttribute("data-page-go");
        goToPage(parseInt(target, 10));
        return;
      }

      var quick = t.closest("[data-quick-nav]");
      if (quick) {
        var kind = quick.getAttribute("data-quick-nav");
        handleQuickNav(kind);
        return;
      }
    });

    // Pincode of failed state handled above; expose keyboard focus restored by replaceState.
    window.addEventListener("popstate", function () {
      parseURL();
      load();
    });
  }

  function removeChip(type, val) {
    var low = String(val).toLowerCase();
    if (type === "brand") {
      state.brands = state.brands.filter(function (b) { return b.toLowerCase() !== low; });
    } else if (type === "occasion") {
      state.occasions = state.occasions.filter(function (o) { return o.toLowerCase() !== low; });
    } else if (type === "gender") {
      state.genders = state.genders.filter(function (g) { return g.toLowerCase() !== low; });
    } else if (type === "price") {
      state.price_ranges = state.price_ranges.filter(function (p) { return p !== val; });
    } else if (type === "cat") {
      state.category = "";
    } else if (type === "tag") {
      state.tag = "";
    } else if (type === "min") {
      state.min_price = null;
    } else if (type === "max") {
      state.max_price = MAX_PRICE;
    } else if (type === "search") {
      state.q = "";
      var searchIn = $("#search-input");
      if (searchIn) searchIn.value = "";
    }
    state.page = 1;
    state.limitAll = false;
    load();
  }

  function handleQuickNav(kind) {
    if (kind === "new") {
      resetFilters(false);
      state.sort = "newest";
    } else if (kind === "Men" || kind === "Women") {
      resetFilters(false);
      state.genders = [kind];
    } else if (kind === "luxury") {
      resetFilters(false);
      state.tag = "Luxury";
    } else if (kind === "sale") {
      resetFilters(false);
      state.sort = "discount";
    } else {
      resetFilters(true);
    }
    state.page = 1;
    load();
    scrollToTop();
  }

  // -------------------------------------------------------------------------
  // Boot
  // -------------------------------------------------------------------------
  function init() {
    if (!document.getElementById("collection-grid")) return;
    parseURL();
    bind();
    load();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
