"""Canonical WatchVerse catalog (20 products) + seed data + serializers."""
from __future__ import annotations

import re
from typing import Any

from .models import Product

IMG = "/static/images/watches"

BRANDS = ["Omega", "TAG Heuer", "Longines", "Montblanc", "Cartier", "Tissot", "Titan", "WatchVerse"]
CATEGORIES = ["Automatic", "Chronograph", "Quartz", "Smart"]
GENDERS = ["Men", "Women", "Unisex"]
OCCASIONS = ["Formal", "Casual", "Sports", "Wedding", "Everyday"]
TAG_FILTERS = ["Dress", "Gold", "Premium", "Under5000", "Sale", "Smart", "Automatic", "Chronograph", "Quartz"]
SORTS = ["featured", "popularity", "rating", "price-asc", "price-desc", "discount", "newest"]


def _gallery(slug: str, extras: int = 0) -> list[str]:
    imgs = [f"{IMG}/{slug}.jpg"]
    for i in range(2, 2 + extras):
        imgs.append(f"{IMG}/{slug}-{i}.jpg")
    return imgs


def _specs(case: str, movement: str, dial: str, strap: str, glass: str, wr: str, reserve: str, functions: str, quick: str) -> dict:
    return {
        "case": case,
        "movement": movement,
        "dial": dial,
        "strap": strap,
        "glass": glass,
        "water_resistance": wr,
        "power_reserve": reserve,
        "functions": functions,
        "quick": quick,
    }


# slug, name, brand, collection, subtitle, category, movement, gender, price, mrp, discount_pct,
# rating, reviews_count, occasion, tags, badge, description, specs, gallery, stock, sku, featured_rank
_PRODUCTS: list[dict[str, Any]] = [
    dict(
        slug="midnight-sovereign", name="Midnight Sovereign Chronograph", brand="WatchVerse", collection="Signature Collection",
        subtitle="41mm • Automatic Chronograph", category="Chronograph", movement="Automatic", gender="Men",
        price=42999, mrp=64999, discount_pct=34, rating=4.8, reviews_count=324,
        occasion=["Formal", "Casual"], tags=["Chronograph", "Automatic", "Premium", "Men", "Sale"],
        badge="BESTSELLER",
        description="The Midnight Sovereign Automatic Chronograph pairs a 41mm brushed 316L stainless steel case with a deep sunburst black dial and warm gold-toned tachymeter accents.",
        specs=_specs("41mm brushed 316L stainless steel, gold-toned tachymeter bezel", "Japanese automatic chronograph, 42-hour power reserve",
                     "Deep sunburst black with gold-toned indices and luminous hands", "Brushed stainless steel bracelet with butterfly clasp",
                     "Scratch-resistant sapphire-coated crystal", "100m / 10 ATM", "42 hours",
                     "Chronograph, tachymeter, date window, luminous hands", "Men • 41mm • Automatic Chronograph"),
        gallery=_gallery("midnight-sovereign", 3), stock=14, sku="WV-MS-4101", featured_rank=0,
    ),
    dict(
        slug="sovereign-gold", name="Sovereign Gold Automatic", brand="WatchVerse", collection="Signature Collection",
        subtitle="40mm • Automatic • Sapphire Glass", category="Automatic", movement="Automatic", gender="Men",
        price=34999, mrp=49999, discount_pct=30, rating=4.9, reviews_count=1284,
        occasion=["Wedding", "Formal"], tags=["Automatic", "Gold", "Premium", "Men", "Sale"],
        badge="BESTSELLER",
        description="18k gold-toned stainless steel bracelet with deep sunburst black dial, exhibition caseback, and 42-hour power reserve.",
        specs=_specs("40mm 18k gold-toned PVD stainless steel, exhibition caseback", "Automatic self-winding, 42-hour power reserve",
                     "Deep sunburst black with gold baton indices", "18k gold-toned stainless steel link bracelet",
                     "Scratch-resistant sapphire crystal", "50m / 5 ATM", "42 hours",
                     "Hours, minutes, sweeping seconds, date", "Men • 40mm • Sapphire Glass"),
        gallery=_gallery("sovereign-gold"), stock=18, sku="WV-SG-4001", featured_rank=1,
    ),
    dict(
        slug="heritage-classic", name="Heritage Classic Automatic", brand="WatchVerse", collection="Heritage Collection",
        subtitle="36mm • Automatic • Leather Strap", category="Automatic", movement="Automatic", gender="Women",
        price=28499, mrp=39999, discount_pct=29, rating=4.8, reviews_count=864,
        occasion=["Formal", "Everyday"], tags=["Automatic", "Dress", "Premium", "Women", "Sale"],
        badge="NEW",
        description="Refined 36mm silver-tone case with ivory guilloché dial and supple Italian alligator-grain leather strap.",
        specs=_specs("36mm polished silver-tone stainless steel", "Automatic self-winding, 38-hour power reserve",
                     "Ivory guilloché with slender Roman indices", "Italian alligator-grain leather, pin buckle",
                     "Domed mineral crystal with sapphire coating", "30m / 3 ATM", "38 hours",
                     "Hours, minutes, seconds, date", "Women • 36mm • Leather Strap"),
        gallery=_gallery("heritage-classic"), stock=16, sku="WV-HC-3602", featured_rank=2,
    ),
    dict(
        slug="noir-chronograph", name="Noir Chronograph Steel", brand="WatchVerse", collection="Sport Collection",
        subtitle="42mm • Chronograph • Steel", category="Chronograph", movement="Quartz Chronograph", gender="Men",
        price=39999, mrp=54999, discount_pct=27, rating=4.9, reviews_count=976,
        occasion=["Sports", "Casual"], tags=["Chronograph", "Premium", "Men", "Sale"],
        badge="TRENDING",
        description="Precision tri-compax chronograph with brushed obsidian steel links, tachymeter bezel, and 100m water resistance.",
        specs=_specs("42mm brushed obsidian-black stainless steel", "Precision quartz chronograph",
                     "Matte black with tri-compax sub-dials", "Brushed obsidian steel link bracelet",
                     "Mineral crystal with sapphire coating", "100m / 10 ATM", "Battery ~3 years",
                     "Chronograph, tachymeter, date, luminous markers", "Men • 42mm • Chronograph"),
        gallery=_gallery("noir-chronograph"), stock=20, sku="WV-NC-4203", featured_rank=3,
    ),
    dict(
        slug="eclat-rosegold", name="Éclat Rose Gold Mesh", brand="WatchVerse", collection="Signature Collection",
        subtitle="36mm • Rose Gold • Mesh", category="Automatic", movement="Automatic", gender="Women",
        price=24999, mrp=34999, discount_pct=29, rating=4.7, reviews_count=612,
        occasion=["Wedding", "Formal", "Everyday"], tags=["Automatic", "Gold", "Dress", "Women", "Sale"],
        badge="LIMITED",
        description="Refined 36mm rose-gold case with mother-of-pearl dial, minimalist baton indices and a supple Milanese mesh bracelet.",
        specs=_specs("36mm polished rose-gold PVD stainless steel", "Automatic self-winding, 38-hour power reserve",
                     "Mother-of-pearl with baton indices", "Rose-gold Milanese mesh with sliding clasp",
                     "Scratch-resistant sapphire crystal", "30m / 3 ATM", "38 hours",
                     "Hours, minutes, sweeping seconds", "Women • 36mm • Mesh Bracelet"),
        gallery=_gallery("eclat-rosegold"), stock=10, sku="WV-ER-3604", featured_rank=4,
    ),
    dict(
        slug="titan-celestor-smart", name="Celestor AMOLED Smart", brand="Titan", collection="Smart Collection",
        subtitle="44mm • AMOLED • BT Calling", category="Smart", movement="Digital Smart", gender="Unisex",
        price=11999, mrp=15999, discount_pct=25, rating=4.8, reviews_count=530,
        occasion=["Sports", "Everyday"], tags=["Smart", "Men", "Women", "Sale"],
        badge="NEW",
        description="AMOLED always-on display, Bluetooth calling, built-in GPS, and 7-day battery endurance.",
        specs=_specs("44mm zinc-alloy case with ceramic bezel", "1.43\" AMOLED always-on display, Bluetooth 5.3",
                     "AMOLED touchscreen with 466x466 resolution", "Quick-release fluoroelastomer strap",
                     "Scratch-resistant mineral glass", "IP68 dust & splash resistant", "Up to 7 days",
                     "BT calling, GPS, SpO2, heart rate, 100+ sport modes", "Unisex • 44mm • BT Calling"),
        gallery=_gallery("titan-celestor-smart"), stock=32, sku="TT-CS-4405", featured_rank=5,
    ),
    dict(
        slug="aurelia-classic", name="Aurelia Classic 40mm", brand="WatchVerse", collection="Heritage Collection",
        subtitle="40mm • Quartz • Sapphire Glass", category="Quartz", movement="Japanese Quartz", gender="Men",
        price=4995, mrp=6499, discount_pct=23, rating=4.8, reviews_count=742,
        occasion=["Everyday", "Casual", "Formal"], tags=["Quartz", "Dress", "Men", "Under5000", "Sale"],
        badge="BESTSELLER",
        description="Japanese quartz movement with scratch-resistant sapphire glass and hand-stitched black leather strap.",
        specs=_specs("40mm polished stainless steel", "Japanese quartz, battery ~3 years",
                     "Clean ivory-white with slim baton indices", "Hand-stitched black genuine leather",
                     "Scratch-resistant sapphire glass", "30m / 3 ATM", "Battery ~3 years",
                     "Hours, minutes, seconds, date", "Men • 40mm • Sapphire Glass"),
        gallery=_gallery("aurelia-classic"), stock=40, sku="WV-AC-4006", featured_rank=6,
    ),
    dict(
        slug="meridian-chrono", name="Meridian Chrono 42mm", brand="WatchVerse", collection="Sport Collection",
        subtitle="42mm • Chronograph • Leather", category="Chronograph", movement="Quartz Chronograph", gender="Men",
        price=4799, mrp=5999, discount_pct=20, rating=4.7, reviews_count=418,
        occasion=["Casual", "Everyday"], tags=["Chronograph", "Quartz", "Men", "Under5000", "Sale"],
        badge="TRENDING",
        description="Two-tone champagne dial chronograph with saddle-tan leather strap and luminous hands.",
        specs=_specs("42mm brushed stainless steel", "Quartz chronograph, battery ~3 years",
                     "Two-tone champagne with three sub-dials", "Saddle-tan leather with white stitching",
                     "Mineral crystal with sapphire coating", "50m / 5 ATM", "Battery ~3 years",
                     "Chronograph, luminous hands, date", "Men • 42mm • Stainless Steel"),
        gallery=_gallery("meridian-chrono"), stock=35, sku="WV-MC-4207", featured_rank=7,
    ),
    dict(
        slug="minimal-steel", name="Minimal Steel 38mm", brand="WatchVerse", collection="Heritage Collection",
        subtitle="38mm • Quartz • 5ATM Water Resistant", category="Quartz", movement="Japanese Quartz", gender="Unisex",
        price=4299, mrp=4999, discount_pct=14, rating=4.6, reviews_count=389,
        occasion=["Everyday", "Casual", "Formal"], tags=["Quartz", "Dress", "Women", "Men", "Under5000", "Sale"],
        badge="VALUE PICK",
        description="Unisex 38mm brushed steel dress watch with a minimalist matte dial, 5ATM water resistance, and sapphire-coated crystal.",
        specs=_specs("38mm brushed stainless steel", "Japanese quartz, battery ~3 years",
                     "Minimal matte white with slim indices", "Brushed stainless steel mesh-style bracelet",
                     "Mineral crystal with sapphire coating", "50m / 5 ATM", "Battery ~3 years",
                     "Hours, minutes, seconds", "Unisex • 38mm • 5ATM Water Resistant"),
        gallery=_gallery("minimal-steel"), stock=42, sku="WV-MS-3808", featured_rank=8,
    ),
    dict(
        slug="omega-seamaster", name="Seamaster Diver 300M", brand="Omega", collection="Swiss Luxury",
        subtitle="41mm • Automatic • Stainless Steel", category="Automatic", movement="Automatic (Co-Axial Master Chronometer)", gender="Men",
        price=315200, mrp=394000, discount_pct=20, rating=4.8, reviews_count=326,
        occasion=["Sports", "Formal"], tags=["Automatic", "Premium", "Men", "Sale", "Luxury"],
        badge="LUXURY",
        description="Co-Axial Master Chronometer calibre with ceramic wave-pattern blue dial, helium escape valve, and 300m water resistance.",
        specs=_specs("41mm stainless steel with ceramic wave dial", "Omega Co-Axial Master Chronometer, 55-hour reserve",
                     "Laser-engraved ceramic blue wave pattern", "Brushed stainless steel bracelet with diver extension",
                     "Domed scratch-resistant sapphire, AR coating", "300m / 30 ATM", "55 hours",
                     "Helium escape valve, date, luminous markers", "Men • 41mm • Automatic • Stainless Steel"),
        gallery=_gallery("omega-seamaster"), stock=5, sku="OM-SM-4109", featured_rank=99,
    ),
    dict(
        slug="tag-carrera", name="Carrera Chronograph", brand="TAG Heuer", collection="Swiss Luxury",
        subtitle="42mm • Automatic • Steel", category="Chronograph", movement="Automatic Chronograph", gender="Men",
        price=289000, mrp=340000, discount_pct=15, rating=4.7, reviews_count=214,
        occasion=["Sports", "Casual"], tags=["Chronograph", "Automatic", "Premium", "Men", "Sale", "Luxury"],
        badge="LUXURY",
        description="Signature motorsport chronograph with black tachymeter dial, high-contrast orange hands, and 80-hour power reserve.",
        specs=_specs("42mm fine-brushed and polished steel", "Automatic chronograph, 80-hour power reserve",
                     "Black tachymeter dial with orange central hand", "Brushed steel H-shaped bracelet",
                     "Domed sapphire crystal with double AR coating", "100m / 10 ATM", "80 hours",
                     "Chronograph, tachymeter, date", "Men • 42mm • Automatic • Steel"),
        gallery=_gallery("tag-carrera"), stock=6, sku="TH-TC-4210", featured_rank=99,
    ),
    dict(
        slug="longines-master", name="Master Collection", brand="Longines", collection="Swiss Luxury",
        subtitle="40mm • Automatic • Leather", category="Automatic", movement="Automatic", gender="Men",
        price=147600, mrp=180000, discount_pct=18, rating=4.6, reviews_count=189,
        occasion=["Formal", "Wedding"], tags=["Automatic", "Dress", "Premium", "Men", "Sale", "Luxury"],
        badge="LUXURY",
        description="Classic barleycorn silver dial with painted Roman numerals, blued steel hands, and brown alligator leather strap.",
        specs=_specs("40mm polished stainless steel", "Automatic, 64-hour power reserve",
                     "Silver barleycorn with painted Roman numerals", "Brown alligator leather strap",
                     "Scratch-resistant sapphire crystal", "30m / 3 ATM", "64 hours",
                     "Hours, minutes, seconds, date", "Men • 40mm • Automatic • Leather"),
        gallery=_gallery("longines-master"), stock=7, sku="LG-MC-4011", featured_rank=99,
    ),
    dict(
        slug="montblanc-gmt", name="1858 Geosphere GMT", brand="Montblanc", collection="Swiss Luxury",
        subtitle="42mm • Automatic • Bronze", category="Automatic", movement="Automatic GMT", gender="Men",
        price=262500, mrp=350000, discount_pct=25, rating=4.9, reviews_count=142,
        occasion=["Casual", "Sports"], tags=["Automatic", "Premium", "Men", "Sale", "Luxury"],
        badge="LUXURY",
        description="Worldtimer complication with dual rotating northern and southern hemisphere globes in a satin-finished bronze case.",
        specs=_specs("42mm satin-finished bronze", "Automatic manufacture calibre with GMT complication",
                     "Black with dual hemisphere worldtimer globes", "Vintage brown Sfumato leather strap",
                     "Domed sapphire crystal with AR coating", "100m / 10 ATM", "42 hours",
                     "GMT, worldtimer, date, luminous hands", "Men • 42mm • Automatic • Bronze"),
        gallery=_gallery("montblanc-gmt"), stock=4, sku="MB-GM-4212", featured_rank=99,
    ),
    dict(
        slug="cartier-santos", name="Santos de Cartier Medium", brand="Cartier", collection="Swiss Luxury",
        subtitle="35mm • Automatic • Steel", category="Automatic", movement="Automatic", gender="Unisex",
        price=385000, mrp=425000, discount_pct=10, rating=4.9, reviews_count=278,
        occasion=["Formal", "Wedding"], tags=["Automatic", "Dress", "Premium", "Men", "Women", "Sale", "Luxury"],
        badge="ICONIC",
        description="Iconic square bezel with exposed screws, silvered opaline dial, and QuickSwitch interchangeable steel bracelet.",
        specs=_specs("35mm satin-finished steel square bezel with exposed screws", "Automatic, 42-hour power reserve",
                     "Silvered opaline with Roman numerals and blued sword hands", "QuickSwitch interchangeable steel bracelet",
                     "Sapphire crystal, both sides AR coated", "100m / 10 ATM", "42 hours",
                     "Hours, minutes, seconds, date", "Unisex • 35mm • Automatic • Steel"),
        gallery=_gallery("cartier-santos"), stock=3, sku="CT-SD-3513", featured_rank=99,
    ),
    dict(
        slug="tissot-prx", name="PRX Powermatic 80", brand="Tissot", collection="Swiss Luxury",
        subtitle="40mm • Automatic • Steel", category="Automatic", movement="Automatic (Powermatic 80)", gender="Men",
        price=62500, mrp=71000, discount_pct=12, rating=4.8, reviews_count=512,
        occasion=["Casual", "Everyday"], tags=["Automatic", "Dress", "Premium", "Men", "Sale", "Luxury"],
        badge="POPULAR",
        description="1978-inspired integrated bracelet sports watch featuring an ice-blue waffle dial and 80-hour Powermatic movement.",
        specs=_specs("40mm tonneau-shaped brushed steel", "Powermatic 80 automatic, 80-hour power reserve",
                     "Ice-blue waffle dial with luminous indices", "Integrated brushed stainless steel bracelet",
                     "Scratch-resistant sapphire crystal", "100m / 10 ATM", "80 hours",
                     "Hours, minutes, seconds, date", "Men • 40mm • Automatic • Steel"),
        gallery=_gallery("tissot-prx"), stock=11, sku="TS-PX-4014", featured_rank=99,
    ),
    dict(
        slug="omega-constellation", name="Constellation Rose Gold", brand="Omega", collection="Swiss Luxury",
        subtitle="34mm • Automatic • Rose Gold", category="Automatic", movement="Automatic", gender="Women",
        price=142000, mrp=165000, discount_pct=14, rating=4.9, reviews_count=164,
        occasion=["Wedding", "Formal"], tags=["Automatic", "Gold", "Dress", "Premium", "Women", "Sale", "Luxury"],
        badge="WOMEN",
        description="Timeless Constellation claws with mother-of-pearl dial and fine Milanese rose gold mesh bracelet.",
        specs=_specs("34mm rose-gold PVD steel with signature claws", "Automatic Co-Axial movement",
                     "White mother-of-pearl with diamond-set hour markers", "Rose-gold Milanese mesh bracelet",
                     "Scratch-resistant sapphire crystal", "50m / 5 ATM", "50 hours",
                     "Hours, minutes, seconds, date", "Women • 34mm • Automatic • Rose Gold"),
        gallery=_gallery("omega-constellation"), stock=6, sku="OM-CN-3415", featured_rank=99,
    ),
    dict(
        slug="titan-edge-ceramic", name="Edge Ceramic Minimal", brand="Titan", collection="Contemporary",
        subtitle="40mm • Quartz • Ceramic", category="Quartz", movement="Quartz", gender="Men",
        price=26995, mrp=31995, discount_pct=16, rating=4.7, reviews_count=420,
        occasion=["Formal", "Everyday"], tags=["Quartz", "Dress", "Premium", "Men", "Sale", "Slim"],
        badge="SLIM",
        description="Ultra-slim 4.4mm sapphire crystal profile crafted in scratch-proof ceramic and brushed steel.",
        specs=_specs("40mm ultra-slim 4.4mm case, brushed steel with ceramic bezel", "Quartz, battery ~3 years",
                     "Matte black minimal dial with slim steel hands", "Black ceramic and steel link bracelet",
                     "Scratch-resistant sapphire crystal", "30m / 3 ATM", "Battery ~3 years",
                     "Hours, minutes, seconds", "Men • 40mm • Quartz • Ceramic"),
        gallery=_gallery("titan-edge-ceramic"), stock=15, sku="TT-EC-4016", featured_rank=99,
    ),
    dict(
        slug="heritage-blue", name="Heritage Blue Chronograph", brand="Omega", collection="Swiss Luxury",
        subtitle="42mm • Automatic Chronograph", category="Chronograph", movement="Automatic Chronograph", gender="Men",
        price=39999, mrp=57999, discount_pct=31, rating=4.7, reviews_count=189,
        occasion=["Sports", "Casual"], tags=["Chronograph", "Automatic", "Premium", "Men", "Sale"],
        badge="HERITAGE",
        description="Deep ocean-blue dial paired with a ceramic tachymeter bezel and Swiss automatic caliber.",
        specs=_specs("42mm brushed stainless steel with ceramic tachymeter bezel", "Swiss automatic chronograph, 48-hour power reserve",
                     "Deep ocean-blue sunburst with silver sub-dials", "Brushed and polished steel bracelet",
                     "Domed sapphire crystal with AR coating", "100m / 10 ATM", "48 hours",
                     "Chronograph, tachymeter, date, luminous hands", "Men • 42mm • Automatic Chronograph"),
        gallery=_gallery("heritage-blue"), stock=9, sku="OM-HB-4217", featured_rank=99,
    ),
    dict(
        slug="abyss-diver", name="Abyss Diver 300m", brand="WatchVerse", collection="Sport Collection",
        subtitle="43mm • Automatic • Diver", category="Automatic", movement="Automatic", gender="Men",
        price=36999, mrp=49999, discount_pct=26, rating=4.8, reviews_count=142,
        occasion=["Sports", "Everyday"], tags=["Automatic", "Premium", "Men", "Sale", "Diver"],
        badge="DIVER",
        description="300m water-resistant dive watch with a unidirectional ceramic bezel, screw-down crown, and luminous markers.",
        specs=_specs("43mm brushed 316L stainless steel", "Automatic, 41-hour power reserve",
                     "Abyss black with blue-tipped luminous markers", "Stainless steel Oyster-style bracelet with dive extension",
                     "Scratch-resistant sapphire crystal", "300m / 30 ATM", "41 hours",
                     "Unidirectional diver bezel, date, luminous hands", "Men • 43mm • Automatic"),
        gallery=_gallery("abyss-diver"), stock=12, sku="WV-AD-4318", featured_rank=99,
    ),
    dict(
        slug="forest-classic", name="Forest Classic Automatic", brand="Titan", collection="Contemporary",
        subtitle="39mm • Green Dial • Steel", category="Automatic", movement="Automatic", gender="Men",
        price=34999, mrp=45999, discount_pct=24, rating=4.6, reviews_count=98,
        occasion=["Casual", "Everyday"], tags=["Automatic", "Dress", "Premium", "Men", "Sale"],
        badge="TRENDING",
        description="Emerald sunburst green dial with applied silver indices and solid stainless steel bracelet.",
        specs=_specs("39mm polished stainless steel", "Automatic, 40-hour power reserve",
                     "Emerald sunburst green with applied silver indices", "Solid stainless steel link bracelet",
                     "Scratch-resistant sapphire crystal", "50m / 5 ATM", "40 hours",
                     "Hours, minutes, sweeping seconds, date", "Men • 39mm • Green Dial • Steel"),
        gallery=_gallery("forest-classic"), stock=13, sku="TT-FC-3919", featured_rank=99,
    ),
]

_PDP_OVERRIDES: dict[str, dict[str, Any]] = {
    # Values shown on the original product-detail prototype take precedence for its hero product.
    "sovereign-gold": {"subtitle": "40mm • Automatic • Sapphire Glass", "sku": "WV-SG-4001"},
}

SEED_REVIEW_AUTHORS = [
    ("Rohan Kapoor", "Mumbai"), ("Ananya Iyer", "Bengaluru"), ("Arjun Mehta", "Delhi"),
    ("Priya Sharma", "Pune"), ("Karan Malhotra", "Chandigarh"), ("Sneha Reddy", "Hyderabad"),
]

# Generic review sentence stems keyed loosely by product category/tags to keep seeds specific.
_REVIEW_TEXT = {
    "sovereign-gold": [
        "The gold finish looks far richer in person. Delivered to Mumbai in under 24 hours in the signature walnut presentation box.",
        "Wears beautifully with formals and the sunburst dial catches light all day. The automatic movement keeps excellent time.",
    ],
    "heritage-classic": [
        "Bought this for my wife and she hasn't taken it off. The ivory guilloché dial is so elegant on her wrist.",
        "The leather strap was supple from day one. Looks like a watch twice its price.",
    ],
    "noir-chronograph": [
        "The all-black steel look is a compliment magnet. Chronograph pushers feel crisp and premium.",
        "Great wrist presence and the lume is strong. Packaging and delivery were flawless.",
    ],
    "eclat-rosegold": [
        "The mother-of-pearl dial and rose gold mesh are stunning together. Lightweight and very dressy.",
        "Got so many compliments at a wedding. The mesh strap sizes perfectly with the sliding clasp.",
    ],
    "titan-celestor-smart": [
        "AMOLED screen is bright and the Bluetooth calling is genuinely clear. Battery easily lasts a week.",
        "Excellent value smartwatch. GPS locking is quick and the build feels solid for the price.",
    ],
    "aurelia-classic": [
        "Incredible watch under ₹5,000. The sapphire glass and clean ivory dial make it look far more expensive.",
        "Daily driver for the office. Light, accurate and the black leather strap is very comfortable.",
    ],
    "meridian-chrono": [
        "The two-tone champagne dial looks amazing in daylight. A lot of watch for the price.",
        "Comfortable leather strap and the chronograph is a nice bonus at this price point.",
    ],
    "minimal-steel": [
        "Understated, clean and comfortable. My partner and I share it — works great as a unisex watch.",
        "Solid build, 5ATM rating gives confidence and the minimalist dial goes with everything.",
    ],
    "midnight-sovereign": [
        "Delivered to Mumbai in under 24 hours in the signature walnut presentation box. Instant compliment magnet at formal dinners.",
        "The gold-toned tachymeter accents set off the black dial beautifully. Build quality feels far above the price.",
        "A proper automatic chronograph at a fair price. Ordering through the WatchVerse AI assistant was effortless.",
    ],
}


def product_seed_dicts() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for raw in _PRODUCTS:
        p = dict(raw)
        p.update(_PDP_OVERRIDES.get(p["slug"], {}))
        p["image"] = f"{IMG}/{p['slug']}.jpg"
        p["gallery"] = [{"src": g, "alt": f"{p['name']} view {i + 1}"} for i, g in enumerate(p["gallery"])]
        p["is_featured"] = p["featured_rank"] <= 8
        rows.append(p)
    return rows


def seed_reviews_for(product: Product) -> list[dict[str, Any]]:
    texts = _REVIEW_TEXT.get(product.slug) or [
        product.description,
        f"Excellent finishing on the {product.name}. Genuine {product.brand} quality and fast insured delivery.",
        "Looks even better in person and arrived in premium WatchVerse packaging. Highly recommended.",
    ]
    out: list[dict[str, Any]] = []
    for i, text in enumerate(texts[:3]):
        author, city = SEED_REVIEW_AUTHORS[(i + len(product.slug)) % len(SEED_REVIEW_AUTHORS)]
        out.append({
            "author": author,
            "rating": 5.0 if i == 0 else 4.0,
            "title": "Verified purchase" if i == 0 else "Worth every rupee",
            "text": text,
            "verified": True,
            "days_ago": 6 + i * 17,
            "city": city,
        })
    return out


# ---------------------------------------------------------------------------
# Serialization helpers (kept in one place so API + AI share the same shape)
# ---------------------------------------------------------------------------
def discount_label(pct: int) -> str:
    return f"{int(pct)}% OFF"


def gallery_items(p: Product) -> list[dict[str, str]]:
    items = p.gallery or [{"src": p.image, "alt": p.name}]
    out = []
    for i, g in enumerate(items):
        if isinstance(g, str):
            out.append({"src": g, "alt": f"{p.name} view {i + 1}"})
        else:
            out.append({"src": g.get("src", p.image), "alt": g.get("alt") or f"{p.name} view {i + 1}"})
    if not out:
        out = [{"src": p.image, "alt": p.name}]
    return out


def specs_detail(p: Product) -> dict:
    d = dict(p.specs or {})
    d.setdefault("case", "Stainless steel")
    d.setdefault("movement", p.movement)
    d.setdefault("dial", "")
    d.setdefault("strap", "")
    d.setdefault("glass", "Scratch-resistant mineral crystal")
    d.setdefault("water_resistance", "30m / 3 ATM")
    d.setdefault("power_reserve", "—")
    d.setdefault("functions", "Hours, minutes, seconds")
    return d


def serialize_product(p: Product, *, include_description: bool = True) -> dict[str, Any]:
    specs = specs_detail(p)
    quick = (p.specs or {}).get("quick") or p.subtitle
    out: dict[str, Any] = {
        "id": p.slug,
        "slug": p.slug,
        "name": p.name,
        "title": p.name,
        "brand": p.brand,
        "brand_upper": p.brand.upper(),
        "collection": p.collection,
        "subtitle": p.subtitle,
        "specs": quick,
        "specs_detail": specs,
        "category": p.category,
        "movement": p.movement,
        "gender": p.gender,
        "audience": p.gender,
        "price": p.price,
        "mrp": p.mrp,
        "discount_pct": p.discount_pct,
        "discountPct": p.discount_pct,
        "discount": discount_label(p.discount_pct),
        "rating": p.rating,
        "reviews": p.reviews_count,
        "reviews_count": p.reviews_count,
        "occasion": p.occasion or [],
        "tags": p.tags or [],
        "badge": p.badge,
        "image": p.image,
        "img": p.image,
        "gallery": gallery_items(p),
        "stock": p.stock,
        "in_stock": p.stock > 0,
        "sku": p.sku,
        "is_featured": p.is_featured,
        "featured_rank": p.featured_rank,
        "desc": p.description,
    }
    if include_description:
        out["description"] = p.description
    return out


def product_matches(p: Product, *, featured: bool | None = None, brand: str | None = None,
                    category: str | None = None, gender: str | None = None, occasion: str | None = None,
                    tag: str | None = None) -> bool:
    if featured is not None and p.is_featured != featured:
        return False
    if brand and p.brand.lower() != brand.lower():
        return False
    if category and p.category.lower() != category.lower():
        return False
    if gender:
        g = gender.lower()
        if p.gender.lower() != g:
            return False
    if occasion and occasion.lower() not in [o.lower() for o in (p.occasion or [])]:
        return False
    if tag and tag.lower() not in [t.lower() for t in (p.tags or [])]:
        return False
    return True


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def search_products(products: list[Product], q: str | None = None) -> list[Product]:
    if not q or not q.strip():
        return list(products)
    qn = _norm(q)
    tokens = [t for t in qn.split() if len(t) >= 2 and t not in {"watch", "watches", "the", "for", "with", "and"}]
    if not tokens:
        return list(products)

    def hay(p: Product) -> str:
        return _norm(" ".join([
            p.name, p.brand, p.collection, p.subtitle, p.category, p.movement, p.gender,
            p.description, " ".join(p.occasion or []), " ".join(p.tags or []), p.sku, p.slug,
        ]))

    scored: list[tuple[int, Product]] = []
    for p in products:
        h = hay(p)
        score = 0
        if qn and qn in h:
            score += 10
        for t in tokens:
            if t in h:
                score += 2
        if score:
            scored.append((score, p))
    scored.sort(key=lambda x: (-x[0], x[1].featured_rank, x[1].id or 0))
    return [p for _, p in scored]
