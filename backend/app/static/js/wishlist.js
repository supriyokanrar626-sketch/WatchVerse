/* WatchVerse wishlist page: saved timepieces, move to bag, remove. */
(function () {
  "use strict";

  var WV = window.WV;
  if (!WV) return;

  var movingAll = false;

  function $(sel, root) { return (root || document).querySelector(sel); }
  function esc(v) { return WV.esc(v); }
  function inr(n) { return WV.formatINR(Math.round(Number(n) || 0)); }
  function setText(target, text) {
    var el = typeof target === "string" ? $(target) : target;
    if (el) el.textContent = text == null ? "" : String(text);
  }

  function wishlistData() {
    var w = WV.state.wishlist || {};
    var items = Array.isArray(w.items) ? w.items : [];
    var total = Number(w.total);
    if (!isFinite(total) || total <= 0) {
      total = items.reduce(function (sum, it) { return sum + Number(it.price || 0); }, 0);
    }
    return {
      items: items,
      count: Number(w.count != null ? w.count : items.length),
      total: total
    };
  }

  function wishItemHTML(p) {
    var slug = String(p.slug || "");
    var href = "/watches/" + encodeURIComponent(slug);
    var brand = p.brand_upper || String(p.brand || "").toUpperCase();
    var specs = p.specs || [p.gender, p.movement].filter(Boolean).join(" • ");
    var price = Number(p.price || 0);
    var mrp = Number(p.mrp || 0);
    var discount = p.discount || (Number(p.discount_pct || 0) > 0 ? Number(p.discount_pct) + "% OFF" : "");
    var rating = Number(p.rating || 0);
    var reviews = Number(p.reviews_count || 0).toLocaleString("en-IN");
    return (
      '<article data-wish-item="' + esc(slug) + '" class="wv-line-item bg-surface-card border border-outline-variant rounded-lg p-gutter-md flex flex-col sm:flex-row gap-gutter-md">' +
        '<a href="' + href + '" class="w-full sm:w-28 h-44 sm:h-28 rounded-md overflow-hidden bg-surface-container shrink-0 block" aria-label="View ' + esc(p.name) + '">' +
          '<img src="' + esc(p.image || "") + '" alt="' + esc(p.name) + '" loading="lazy" class="w-full h-full object-cover">' +
        "</a>" +
        '<div class="flex-1 min-w-0 flex flex-col gap-2">' +
          '<div class="flex items-start justify-between gap-2">' +
            '<div class="min-w-0">' +
              '<span class="font-label text-label-sm tracking-widest uppercase text-secondary">' + esc(brand) + "</span>" +
              '<h3 class="font-title text-title-md text-primary"><a href="' + href + '" class="hover:text-secondary transition-colors">' + esc(p.name) + "</a></h3>" +
              '<p class="font-body text-label-sm text-on-surface-variant mt-0.5">' + esc(specs) + "</p>" +
            "</div>" +
            '<button type="button" data-wishlist-remove="' + esc(slug) + '" aria-label="Remove ' + esc(p.name) + ' from wishlist" class="w-8 h-8 rounded-full flex items-center justify-center text-on-surface-variant hover:bg-surface-container hover:text-error transition-colors shrink-0">' +
              '<span class="material-symbols-outlined text-title-md" aria-hidden="true">close</span>' +
            "</button>" +
          "</div>" +
          '<div class="flex flex-wrap items-baseline gap-2">' +
            '<span class="font-title text-title-md text-primary tabular-nums">' + inr(price) + "</span>" +
            (mrp > price ? '<span class="font-body text-label-sm text-on-surface-variant line-through tabular-nums">' + inr(mrp) + "</span>" : "") +
            (discount ? '<span class="px-2 py-0.5 rounded-sm bg-success-container text-on-success-container font-label text-label-sm">' + esc(discount) + "</span>" : "") +
          "</div>" +
          '<div class="flex items-center gap-1 font-label text-label-sm text-primary">' +
            '<span class="material-symbols-outlined text-title-md text-accent-gold" style="font-variation-settings: \'FILL\' 1;" aria-hidden="true">star</span>' +
            "<span>" + rating.toFixed(1) + "</span>" +
            '<span class="text-on-surface-variant">(' + reviews + " reviews)</span>" +
          "</div>" +
          '<div class="flex flex-wrap items-center gap-2 pt-1 mt-auto">' +
            '<button type="button" data-wishlist-move="' + esc(slug) + '" class="inline-flex items-center gap-1.5 px-4 py-2 rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-secondary transition-colors">' +
              '<span class="material-symbols-outlined text-title-md" aria-hidden="true">shopping_bag</span>' +
              "<span>Move to Bag</span>" +
            "</button>" +
            '<a href="' + href + '" class="inline-flex items-center gap-1.5 px-4 py-2 rounded-sm border border-outline-variant text-primary font-label text-label-lg hover:border-primary transition-colors">' +
              "<span>View Details</span>" +
              '<span class="material-symbols-outlined text-title-md" aria-hidden="true">arrow_forward</span>' +
            "</a>" +
          "</div>" +
        "</div>" +
      "</article>"
    );
  }

  function emptyWishlistHTML() {
    return (
      '<div class="bg-surface-card border border-dashed border-outline-variant rounded-lg p-gutter-xl text-center flex flex-col items-center gap-gutter-sm">' +
        '<span class="w-14 h-14 rounded-full bg-surface-container flex items-center justify-center text-on-surface-variant" aria-hidden="true">' +
          '<span class="material-symbols-outlined text-headline-lg">favorite</span>' +
        "</span>" +
        "<div>" +
          '<h3 class="font-headline text-headline-md text-primary">Your wishlist is empty</h3>' +
          '<p class="font-body text-body-md text-on-surface-variant mt-1">Tap the heart on any timepiece to save it here for later — or ask our AI concierge for a shortlist.</p>' +
        "</div>" +
        '<div class="flex flex-wrap items-center justify-center gap-2">' +
          '<a href="/watches" class="inline-flex items-center gap-2 px-6 py-3 rounded-sm bg-primary text-on-primary font-label text-label-lg hover:bg-secondary transition-colors">' +
            "<span>Explore Watches</span>" +
            '<span class="material-symbols-outlined text-title-md" aria-hidden="true">arrow_forward</span>' +
          "</a>" +
          '<button type="button" id="wishlist-empty-ai-btn" class="inline-flex items-center gap-2 px-6 py-3 rounded-sm border border-primary text-primary font-label text-label-lg hover:bg-surface-container transition-colors">' +
            '<span class="material-symbols-outlined text-title-md" aria-hidden="true">auto_awesome</span>' +
            "<span>Ask WatchVerse AI</span>" +
          "</button>" +
        "</div>" +
      "</div>"
    );
  }

  function render() {
    var w = wishlistData();
    var itemsEl = $("#wishlist-page-items");
    if (itemsEl) {
      itemsEl.innerHTML = w.items.length ? w.items.map(wishItemHTML).join("") : emptyWishlistHTML();
    }
    setText("#wish-sum-count", w.count + (w.count === 1 ? " item" : " items"));
    setText("#wish-sum-total", inr(w.total));

    var moveBtn = $("#move-all-cart-btn");
    if (moveBtn) {
      var empty = !w.items.length;
      moveBtn.classList.toggle("opacity-60", empty);
      moveBtn.setAttribute("aria-disabled", empty ? "true" : "false");
    }
  }

  function bind() {
    var moveAll = $("#move-all-cart-btn");
    if (moveAll) {
      moveAll.addEventListener("click", async function (e) {
        e.preventDefault();
        if (movingAll) return;
        var w = wishlistData();
        if (!w.items.length) {
          WV.toast("Your wishlist is empty — save a watch first.");
          return;
        }
        movingAll = true;
        moveAll.classList.add("opacity-60", "pointer-events-none");
        moveAll.setAttribute("aria-busy", "true");
        var ok = await WV.moveWishlist();
        movingAll = false;
        moveAll.classList.remove("opacity-60", "pointer-events-none");
        moveAll.removeAttribute("aria-busy");
        if (ok) window.location.href = "/checkout";
      });
    }

    var menuWish = $("#menu-wish-btn");
    if (menuWish) {
      menuWish.addEventListener("click", function () {
        try { window.scrollTo({ top: 0, behavior: "smooth" }); } catch (e) { window.scrollTo(0, 0); }
      });
    }

    // Empty-state AI concierge prompt (delegated because the empty state is re-rendered).
    document.addEventListener("click", function (e) {
      var t = e.target;
      if (t && t.closest && t.closest("#wishlist-empty-ai-btn")) {
        e.preventDefault();
        WV.openAi("Recommend a watch gift under ₹10,000");
      }
    });
  }

  function init() {
    if (!document.getElementById("wishlist-page-items")) return;
    bind();
    WV.on("wishlist:updated", render);
    WV.ready.then(function () { render(); });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();
