"""Deterministic language understanding helpers for WatchVerse AI.

Handles English + Banglish/Bengali-flavoured commands, price parsing,
product alias matching, feature extraction and checkout prefill parsing.
"""
from __future__ import annotations

import re
from typing import Any

from .models import Product

BENGALI_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
BENGALI_WORDS = {
    "টাকার": " taka ", "টাকা": " taka ", "দাম": " price ", "নিচে": " niche ", "কম": " kom ", "সস্তা": " cheapest ",
    "সেরা": " best ", "যোগ": " add ", "করুন": " korun ", "করো": " koro ", "কর": " koro ", "দেখাও": " dekhao ",
    "দেখান": " dekhao ", "অর্ডার": " order ", "কার্ট": " cart ", "ব্যাগ": " bag ", "পছন্দ": " wishlist ",
    "মুছে": " clear ", "ফেলো": " dao ", "চেকআউট": " checkout ", "কুপন": " coupon ", "ওয়াচ": " watch ",
    "ঘড়ি": " watch ", "পুরুষ": " men ", "মহিলা": " women ", "বিয়ে": " wedding ", "উপহার": " gift ",
    "হাজার": " thousand ", "লাখ": " lakh ", "মধ্যে": " moddhe ", "উপরে": " upor ", "বেশি": " beshi ",
    "জন্য": " for ", "চাই": " chahiye ", "কত": " koto ", "এর": " er ", "এবং": " and ", "আমার": " my ",
    "নাম": " name ", "ঠিকানা": " address ", "শহর": " city ", "পিন": " pincode ", "ক্যাশ": " cash ",
    "কার্ড": " card ", "ও": " and ", "সাজেস্ট": " suggest ", "সুপারিশ": " recommend ", "ভালো": " best ",
    "বাজেট": " budget ", "দামে": " price ", "সস্তায়": " cheap ", "দেখাচ্ছ": " dekhao ",
    "পছন্দের": " favourite ", "অটোমেটিক": " automatic ",
    "ক্রোনোগ্রাফ": " chronograph ", "স্মার্টওয়াচ": " smartwatch ", "মহিলাদের": " women ", "পুরুষদের": " men ",
    "মেয়েদের": " women ", "মেয়ে": " women ", "ছেলেদের": " men ", "ছেলে": " men ",
    # Smart / anaphora / ordinals
    "স্মার্ট": " smart ", "এটা": " eta ", "এটি": " eta ", "ওটা": " oita ", "ওটি": " oita ", "সেটা": " oita ",
    "প্রথম": " first ", "দ্বিতীয়": " second ", "তৃতীয়": " third ", "শেষ": " last ",
    # Ranges ("৫ হাজার থেকে ১০ হাজার", "১০ হাজার পর্যন্ত", "৫০০০ এর জন্য")
    "থেকে": " theke ", "পর্যন্ত": " porjonto ", "জন্যও": " for ",
    # Greetings / pleasantries
    "ধন্যবাদ": " thanks ", "হ্যালো": " hello ", "হাই": " hi ", "নমস্কার": " namaste ", "নমস্তে": " namaste ",
    "আপনি কে": " who are you ", "তুমি কে": " who are you ",
    # FAQ / policy vocabulary
    "বদলানোর": " exchange ", "বদলানো": " exchange ", "বদল": " exchange ", "এক্সচেঞ্জ": " exchange ",
    "ফেরত": " return ", "রিটার্ন": " return ", "ফেরানো": " return ", "রিফান্ড": " refund ",
    "রেন্টি": " warranty ", "রান্টি": " warranty ", "গ্যারান্টি": " warranty ", "গারান্টি": " warranty ",
    "ডেলিভারি": " delivery ", "শিপিং": " shipping ", "কবে": " kobe ", "কখন": " kakhon ",
    "পেমেন্ট": " payment method ", "ইএমআই": " emi ", "কিস্তি": " emi ",
    "সাপোর্ট": " support ", "যোগাযোগ": " contact ", "হেল্পলাইন": " helpline ", "ইমেইল": " email ",
    "বুটিক": " boutique ", "শোরুম": " showroom ", "অরিজিনাল": " original ", "আসল": " genuine ",
}
_DEVANAGARI_HINTS = {
    "karo": "koro", "kar": "koro", "karna": "koro", "kro": "koro", "de": "de", "do": "do", "dedo": "de do",
    "dikhao": "dekhao", "dikha": "dekha", "batao": "batao", "chahiye": "chahiye", "chaiye": "chahiye",
    "hata": "hatao", "hatao": "hatao", "nikal": "nikal", "jodo": "add", "jod": "add", "dal": "add",
    "daal": "add", "dalo": "add", "add": "add", "badha": "badhao", "bada": "badhao", "ghata": "komao",
    "kam": "kam", "zyada": "zyada", "jada": "zyada", "kitna": "kitna", "kitne": "kitne", "ka": "ka",
    "ki": "ki", "ke": "ke", "ko": "ko", "se": "se", "me": "me", "mein": "me", "hai": "hai", "hain": "hain",
    "ho": "ho", "gaya": "gaya", "liye": "liye", "matlab": "matlab", "bhai": "bhai", "yaar": "yaar",
    "sasta": "sasta", "saste": "sasta", "mehnga": "expensive", "mehenga": "expensive", "kharidna": "buy",
    "kharido": "buy", "kharid": "buy", "lena": "buy", "le": "buy", "lo": "buy",
}

FEATURE_PATTERNS: list[tuple[str, str]] = [
    ("rose gold", r"\brose[\s-]?gold(?:en)?\b|\brosegold\b"),
    ("gold", r"(?<!rose )(?<!rose-)\bgold(?:en)?\b"),
    ("green", r"\bgreen\b|\bemerald\b"),
    ("blue", r"\bblue\b|\bocean\b|\bice[\s-]?blue\b"),
    ("black", r"\bblack\b|\bobsidian\b|\bnoir\b"),
    ("leather", r"\bleather\b|\balligator\b"),
    ("steel", r"\bsteel\b|\bstainless\b|\bmetal\b"),
    ("ceramic", r"\bceramic\b"),
    ("bronze", r"\bbronze\b"),
    ("mesh", r"\bmesh\b|\bmilanese\b"),
    ("sapphire", r"\bsapphire\b"),
    ("automatic", r"\bautomatic\b|\bauto\b|\bself[\s-]?winding\b|\bmechanical\b"),
    ("chronograph", r"\bchronograph\b|\bchrono\b|\btri[\s-]?compax\b"),
    ("quartz", r"\bquartz\b"),
    ("smart", r"\bsmart\b|\bsmartwatch(?:es)?\b|\bamoled\b|\bbluetooth calling\b|\bbt calling\b|\bfitness band\b"),
    ("diver", r"\bdiver\b|\bdiving\b|\b300m\b|\b300 m\b"),
    ("slim", r"\bslim\b|\bultra[\s-]?slim\b|\bthin\b"),
    ("dress", r"\bdress\b|\bformal wear\b"),
    ("premium", r"\bpremium\b|\bluxury\b|\bhigh[\s-]?end\b|\bdesigner\b"),
    ("luminous", r"\bluminous\b|\blume\b|\bglow\b"),
    ("gmt", r"\bgmt\b|\bworldtime\b|\bworldtimer\b"),
    ("open-heart", r"\bopen[\s-]?heart\b|\bskeleton\b"),
]

BRAND_PATTERNS: list[tuple[str, str]] = [
    ("TAG Heuer", r"\btag[\s-]?heuer\b|\bheuer\b|\btag\b"),
    ("Omega", r"\bomega\b"),
    ("Longines", r"\blongines\b"),
    ("Montblanc", r"\bmont[\s-]?blanc\b"),
    ("Cartier", r"\bcartier\b"),
    ("Tissot", r"\btissot\b"),
    ("Titan", r"\btitan(?!ium)\b"),
    ("WatchVerse", r"\bwatch[\s-]?verse\b"),
]

# Aliases beyond the full product name (all lowercase, normalized).
PRODUCT_ALIASES: dict[str, list[str]] = {
    "midnight-sovereign": ["midnight sovereign chronograph", "midnight sovereign", "sovereign chronograph",
                           "midnight", "sovereign", "midnight sovereign automatic chronograph"],
    "sovereign-gold": ["sovereign gold automatic", "sovereign gold", "gold sovereign", "gold automatic"],
    "heritage-classic": ["heritage classic automatic", "heritage classic", "heritage"],
    "heritage-blue": ["heritage blue chronograph", "heritage blue", "blue chronograph"],
    "noir-chronograph": ["noir chronograph steel", "noir chronograph", "noir chrono", "noir"],
    "eclat-rosegold": ["eclat rose gold mesh", "eclat rose gold", "eclat rosegold", "eclat", "rose gold mesh"],
    "titan-celestor-smart": ["titan celestor smart", "celestor amoled smart", "celestor smart", "celestor amoled",
                             "celestor", "titan smart", "titan smartwatch", "amoled smart", "smartwatch"],
    "aurelia-classic": ["aurelia classic 40mm", "aurelia classic", "aurelia"],
    "meridian-chrono": ["meridian chrono 42mm", "meridian chronograph", "meridian chrono", "meridian"],
    "minimal-steel": ["minimal steel 38mm", "minimal steel", "minimal"],
    "omega-seamaster": ["seamaster diver 300m", "seamaster diver", "omega seamaster", "seamaster", "seamaster 300m",
                        "seamaster 300", "diver 300m", "omega diver"],
    "tag-carrera": ["tag heuer carrera", "carrera chronograph", "tag carrera", "carrera"],
    "longines-master": ["longines master collection", "longines master", "master collection", "longines"],
    "montblanc-gmt": ["1858 geosphere gmt", "montblanc 1858 geosphere", "1858 geosphere", "geosphere gmt",
                      "montblanc gmt", "geosphere", "1858", "1858 geosphere"],
    "cartier-santos": ["santos de cartier medium", "santos de cartier", "cartier santos", "santos", "santos medium"],
    "tissot-prx": ["prx powermatic 80", "tissot prx", "prx powermatic", "prx", "tissot", "powermatic 80"],
    "omega-constellation": ["omega constellation", "constellation rose gold", "constellation"],
    "titan-edge-ceramic": ["titan edge ceramic minimal", "titan edge ceramic", "edge ceramic minimal",
                           "edge ceramic", "titan edge", "edge"],
    "abyss-diver": ["abyss diver 300m", "abyss diver", "abyss"],
    "forest-classic": ["forest classic automatic", "forest classic", "forest", "green dial"],
}

GIFT_WORDS = r"\bgift(?:s|ing)?\b|\bpresent\b|\btoufa\b|\bupohar\b|\bsurprise\b"
MEN_WORDS = r"\bmen'?s?\b|\bman\b|\bgents?\b|\bgentleman\b|\bmale\b|\bboys?\b|\bfather\b|\bdad(?:dy)?\b|\bpapa\b|\bhusband\b|\bbrother\b|\bsons?\b|\bboyfriend\b|\b(fiancé|fiance)\b|\bgroom\b|\buncle\b|\bfor him\b"
WOMEN_WORDS = r"\bwomen'?s?\b|\bwoman\b|\bladies\b|\blady\b|\bfemale\b|\bgirls?\b|\bmother\b|\bmom(?:my)?\b|\bmum(?:my)?\b|\bwife\b|\bsister\b|\bdaughters?\b|\bgirlfriend\b|\b(fiancée|fiancee)\b|\bbride\b|\baunt\b|\bfor her\b"
UNISEX_WORDS = r"\bunisex\b|\bcouples?\b|\bboth of us\b"

_OCCASION_MAP: list[tuple[str, str]] = [
    ("Wedding", r"\bwedding\b|\bmarriage\b|\bshaadi\b|\bshadi\b|\bbiye\b|\bengagement\b|\breception\b|\bgroom\b|\bbride\b"),
    ("Formal", r"\bformal\b|\boffice\b|\bwork(?: wear)?\b|\bparty\b|\bbusiness\b|\binterview\b|\bminimalist office\b"),
    ("Sports", r"\bsports?\b|\bsporty\b|\bgym\b|\bfitness\b|\brunning\b|\bworkout\b|\btrek(?:king)?\b|\badventure\b"),
    ("Casual", r"\bcasual\b|\bweekend\b|\bjeans\b|\bt[\s-]?shirt\b"),
    ("Everyday", r"\beveryday\b|\bdaily\b|\bregular\b|\broz\b|\brozana\b"),
]

_SORT_RULES: list[tuple[str, str]] = [
    ("discount", r"\bbiggest discount\b|\bhighest discount\b|\bmax(?:imum)? discount\b|\bbest deal\b|\bbest offer\b|\blargest discount\b|\bmost off\b|\bsabse zyada off\b|\bzyada discount\b"),
    ("price-asc", r"\bcheapest\b|\blowest price\b|\blow to high\b|\blowest\b|\bsasta\b|\bsaste\b|\bsabse sasta\b|\bsabse kam daam\b|\bsasti\b|\baffordable\b|\beconomical\b|\blow budget\b"),
    ("price-desc", r"\bmost expensive\b|\bhighest price\b|\bhigh to low\b|\bcostliest\b|\bmost costly\b|\bexpensive\b|\bmehnga\b|\bmehenga\b|\bpremium range\b|\bhighest\b"),
    ("popularity", r"\bpopular\b|\btrending\b|\bbest ?sellers?\b|\bmost loved\b|\bmost popular\b|\bhot\b|\bmost wanted\b|\bpeople.?s choice\b"),
    ("newest", r"\bnew arrivals?\b|\bnewest\b|\blatest\b|\bnew launches?\b|\bjust (?:arrived|launched|dropped)\b|\bnaye\b|\bnew collection\b"),
    ("rating", r"\bbest rated\b|\btop rated\b|\bhighest rated\b|\bbest rating\b|\btop reviewed\b|\bhighly rated\b|\btop\b|\bbest\b|\bnumber one\b|\bno\.? ?1\b|\bsabse acha\b|\bsabse achha\b"),
]

_CANCEL_RE = re.compile(
    r"^\s*(?:cancel|stop|abort|never\s?mind|exit|quit|no|nope|nahi|na|nah|thak|band|batal|batal koro|"
    r"cancel koro|cancel korun|cancel kardo|cancel kar do|cancel order|cancel checkout|stop checkout|"
    r"chhodo|chod do|rehne do|rehne do|leave it)\b"
)
_CONFIRM_RE = re.compile(
    r"\b(?:confirm|confirmed|yes|yeah|yep|yup|haan|han|ha|ji|ji haan|ok|okay|place(?: it| the order)?|"
    r"place order|order koro|order korun|order kore dao|confirm koro|confirm korun|book koro|proceed|done|"
    r"go ahead|i confirm|pakka|thik ache|theek hai|sure)\b"
)

QUANTITY_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "a": 1, "an": 1, "single": 1,
                  "ek": 1, "do": 2, "teen": 3, "char": 4, "paanch": 5, "panch": 5}
QUESTION_WORDS = {"what", "why", "how", "when", "where", "who", "which", "whose", "whom", "can", "could",
                  "do", "does", "did", "is", "are", "was", "were", "will", "would", "should", "may", "am",
                  "koto", "kivabe", "keno", "kan", "ki", "kemon", "tell"}


def is_question(text: str) -> bool:
    """True when the message reads like a question (used to avoid swallowing it as a checkout field)."""
    t = (text or "").strip()
    if not t:
        return False
    if "?" in t:
        return True
    first = t.split()[0].strip("\"'.,!:;").lower()
    return first in QUESTION_WORDS


def normalize_text(raw: str) -> str:
    """Lowercase, convert Bengali digits/words, strip commas in numbers, tidy punctuation."""
    text = (raw or "").translate(BENGALI_DIGITS).lower()
    # Longest Bengali phrases first so e.g. স্মার্টওয়াচ isn't eaten by ওয়াচ and বদলানো by বদল.
    for bn in sorted(BENGALI_WORDS, key=len, reverse=True):
        if bn in text:
            text = text.replace(bn, BENGALI_WORDS[bn])
    # Keep Bengali letters out of regex processing.
    text = re.sub(r"[\u0980-\u09FF]+", " ", text)
    # Numbers with Indian/standard comma grouping: 1,00,000 -> 100000
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = text.replace("₹", " rs ").replace("rs.", "rs ").replace("inr", " rs ")
    # Keep letters, digits, spaces and dots inside numbers; hyphens become spaces.
    text = re.sub(r"[^a-z0-9.\s]", " ", text)
    text = re.sub(r"(?<!\d)\.(?!\d)", " ", text)  # remove stray periods, keep decimals
    text = re.sub(r"\s+", " ", text).strip()
    return text


def strip_punct_lower(raw: str) -> str:
    """Lowercase text while keeping commas/colons for structured prefill parsing."""
    text = (raw or "").translate(BENGALI_DIGITS).lower()
    text = text.replace("₹", " rs ")
    text = re.sub(r"(?<=\d),(?=\d)", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def _to_number(value: str, unit: str | None) -> int:
    num = float(value)
    u = (unit or "").lower()
    scale = 1
    if u in {"k", "thousand", "hazar", "hajar", "hazaar"}:
        scale = 1000
    elif u in {"lakh", "lac", "lakhs", "lacs"}:
        scale = 100000
    elif u in {"cr", "crore", "crores"}:
        scale = 10000000
    elif u in {"million", "mn"}:
        scale = 1000000
    elif u in {"hundred"}:
        scale = 100
    return int(round(num * scale))


_NUM_WORD = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}
_UNIT_WORDS = r"k|thousand|hazar|hajar|lakh|lac|lakhs|cr|crore|crores|million|mn"
_UNIT = r"(?:k|thousand|hazar|hajar|lakh|lac|lakhs|lacs|cr|crore|crores|million|mn)"
_NUMB = rf"(?P<v>\d+(?:\.\d+)?)\s*(?P<u>{_UNIT_WORDS})?\b"
_UNIT = _UNIT_WORDS


def _replace_word_numbers(text: str) -> str:
    # "five thousand" / "twenty k" -> "5 thousand" / "20 k"; numbers are converted later.
    words = sorted(_NUM_WORD.keys(), key=len, reverse=True)
    pat = re.compile(rf"\b({'|'.join(words)})\s+({_UNIT_WORDS})\b")

    def repl(m: re.Match) -> str:
        return f"{_NUM_WORD[m.group(1)]} {m.group(2)}"

    return pat.sub(repl, text)


def parse_price(text: str) -> dict[str, Any]:
    """Extract budget constraints. Returns {min_price, max_price, cleaned, matched, label}."""
    t = _replace_word_numbers(text)
    cleaned = t
    min_p: int | None = None
    max_p: int | None = None
    matched = False
    label = ""

    def consume(m: re.Match) -> None:
        nonlocal cleaned
        cleaned = cleaned[:m.start()] + " " + cleaned[m.end():]

    # 1) Ranges: between X and Y | X to Y | X - Y | X se Y | X theke Y (Bengali "from X to Y")
    range_pat = re.compile(
        rf"(?:\bbetween\s+)?\b(?P<v>\d+(?:\.\d+)?)\s*(?P<u>{_UNIT})?\s*(?:and|to|se|theke|-)\s*"
        rf"(?P<v2>\d+(?:\.\d+)?)\s*(?P<u2>{_UNIT})?\b"
    )
    for m in range_pat.finditer(t):
        a = _to_number(m.group("v"), m.group("u"))
        b = _to_number(m.group("v2"), m.group("u2"))
        if a < 100 or b < 100 or a > b * 10:
            continue
        context = t[max(0, m.start() - 16): m.end() + 10]
        has_unit = bool(m.group("u") or m.group("u2"))
        has_price_ctx = bool(re.search(r"\b(?:rs|rupees?|price|budget|between|under|below|about|around|taka|tk|range|theke)\b", context))
        if not (has_unit or has_price_ctx or "between" in m.group(0)):
            continue
        lo, hi = (a, b) if a <= b else (b, a)
        min_p, max_p = lo, hi
        matched = True
        label = f"between ₹{lo:,} and ₹{hi:,}"
        consume(m)
        break

    if not matched:
        # 2) Upper bounds: prefix forms ("under 5000", "budget 5k", "within rs 30000")
        under_pat = re.compile(
            rf"\b(?:under|below|below than|less than|lesser than|less|upto|up to|within|max(?:imum)?|niche|"
            rf"budget(?:\s+(?:of|is|around|under|upto|up to))?|se kam|ke andar|andar)\s*(?:rs\s*)?{_NUMB}"
        )
        m = under_pat.search(cleaned)
        if not m:
            # suffix forms ("5000 se kam", "50k er moddhe", "5000 takar niche", "5000 ghosh er kom")
            suffix_pat = re.compile(
                rf"\b{_NUMB}\s*(?:(?:takar|taka|tk)?\s*"
                rf"(?:(?:rs\s*)?(?:se kam|ke andar|se niche|ya usse kam|or less|or below|max(?:imum)?|"
                rf"(?:er|ke)?\s*(?:moddhe|maddhe|bhitore|bhitre|niche|kom|kam|porjonto|jonno))))\b"
            )
            m = suffix_pat.search(cleaned)
        if m:
            val = _to_number(m.group("v"), m.group("u"))
            if val >= 100 or m.group("u"):
                max_p = val
                matched = True
                label = f"under ₹{val:,}"
                consume(m)
        if not matched:
            around_pat = re.compile(
                rf"\b(?:around|about|approx(?:imately)?|near|roughly|budget of|price of|priced at|taka|tk|rs)\s*(?:rs\s*)?{_NUMB}"
            )
            m = around_pat.search(cleaned)
            if m:
                val = _to_number(m.group("v"), m.group("u"))
                if val >= 100 or m.group("u"):
                    if re.search(r"around|about|approx|near|roughly", m.group(0)):
                        min_p, max_p = int(val * 0.8), int(val * 1.2)
                        label = f"around ₹{val:,}"
                    else:
                        max_p = val
                        label = f"under ₹{val:,}"
                    matched = True
                    consume(m)

    # 3) Lower bounds ("above 1 lakh", "50k se upar", "50000 or more", "starting from 40000")
    low_pat = re.compile(
        rf"\b(?:above|over|more than|greater than|at least|min(?:imum)?|starting(?: from| at)?|from|upor|upar|"
        rf"se upar|se zyada|se jyada|besi|beshi|zyada|jada)\s*(?:rs\s*)?{_NUMB}"
    )
    m = low_pat.search(cleaned)
    if not m:
        low_suffix = re.compile(
            rf"\b{_NUMB}\s*(?:(?:rs\s*)?(?:se upar|se zyada|se jyada|ya usse zyada|or more|or above|plus|"
            rf"(?:er|ke)?\s*(?:upor|upar|beshi|besi)))\b"
        )
        m = low_suffix.search(cleaned)
    if m:
        val = _to_number(m.group("v"), m.group("u"))
        if val >= 100 or m.group("u"):
            min_p = max(min_p or 0, val) or None
            matched = True
            label = f"above ₹{val:,}" if not label else f"{label} and above ₹{val:,}"
            consume(m)

    # 4) Bare currency forms ("rs 5000", "5000 rs", "5000 taka") not consumed yet.
    if max_p is None and min_p is None:
        bare_pat = re.compile(
            rf"(?:\brs\s*(?P<v>\d+(?:\.\d+)?)\s*(?P<u>{_UNIT})?\b|\b(?P<v2>\d+(?:\.\d+)?)\s*(?P<u2>{_UNIT})?\s*(?:rs|taka|tk)\b)"
        )
        m = bare_pat.search(cleaned)
        if m:
            val = _to_number(m.group("v") or m.group("v2"), m.group("u") or m.group("u2"))
            if val >= 100 or m.group("u") or m.group("u2"):
                max_p = val
                matched = True
                label = f"under ₹{val:,}"
                consume(m)

    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return {"min_price": min_p, "max_price": max_p, "cleaned": cleaned, "matched": matched, "label": label}


_ORDINAL_WORDS: dict[str, int] = {
    "first": 0, "1st": 0, "pehla": 0, "pehli": 0, "prothom": 0, "pratham": 0,
    "second": 1, "2nd": 1, "dusra": 1, "doosra": 1, "dusri": 1, "ditio": 1,
    "third": 2, "3rd": 2, "teesra": 2, "tisra": 2, "tritio": 2,
    "fourth": 3, "4th": 3, "chautha": 3, "chotha": 3,
    "fifth": 4, "5th": 4, "panchwa": 4,
    "sixth": 5, "6th": 5,
    "last": -1, "akhri": -1, "aakhri": -1, "sesh": -1,
}


def parse_ordinal(text: str) -> int | None:
    """Find a positional reference in a list of shown watches: returns a 0-based index, -1 for 'last'."""
    if not text:
        return None
    m = re.search(r"\b(?:option|number|no\.?|#|item|watch|card)\s*(\d+)\b", text)
    if m:
        n = int(m.group(1))
        if 1 <= n <= 6:
            return n - 1
    m = re.search(r"\b(\d+)\s*(?:number|no\.?)\b", text)
    if m:
        n = int(m.group(1))
        if 1 <= n <= 6:
            return n - 1
    m = re.search(r"\b(\d+)(?:st|nd|rd|th)\b", text)
    if m:
        n = int(m.group(1))
        if 1 <= n <= 6:
            return n - 1
    for word, idx in sorted(_ORDINAL_WORDS.items(), key=lambda kv: -len(kv[0])):
        if re.search(rf"(?<![a-z0-9]){re.escape(word)}(?![a-z0-9])", text):
            return idx
    return None


def detect_sort(text: str) -> str | None:
    for sort, pat in _SORT_RULES:
        if re.search(pat, text):
            return sort
    return None


def detect_brand(text: str) -> str | None:
    """First brand mentioned (for filtering). Use detect_all_brands for lists."""
    found = detect_all_brands(text)
    return found[0] if found else None


def detect_all_brands(text: str) -> list[str]:
    hits: list[tuple[int, str]] = []
    for brand, pat in BRAND_PATTERNS:
        m = re.search(pat, text)
        if m:
            hits.append((m.start(), brand))
    hits.sort()
    seen: list[str] = []
    for _, b in hits:
        if b not in seen:
            seen.append(b)
    return seen


def _alias_table(products: list[Product]) -> list[tuple[str, str]]:
    have = {p.slug for p in products}
    table: dict[str, str] = {}
    by_slug = {p.slug: p for p in products}
    for slug in have:
        p = by_slug[slug]
        full = normalize_text(p.name)
        if full:
            table.setdefault(full, slug)
        for a in PRODUCT_ALIASES.get(slug, []):
            table.setdefault(normalize_text(a), slug)
    # Longest aliases win.
    return sorted(table.items(), key=lambda kv: (-len(kv[0]), kv[0]))


def match_products(text: str, products: list[Product], *, multi: bool = True) -> list[Product]:
    """Find product mentions using longest non-overlapping alias matches, in text order."""
    if not text:
        return []
    table = _alias_table(products)
    by_slug = {p.slug: p for p in products}
    candidates: list[tuple[int, int, str]] = []
    for alias, slug in table:
        pat = re.compile(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])")
        for m in pat.finditer(text):
            candidates.append((m.start(), m.end(), slug))
    # Prefer longer spans first, then earlier occurrence.
    candidates.sort(key=lambda x: (-(x[1] - x[0]), x[0]))
    accepted: list[tuple[int, int, str]] = []
    used_slugs: set[str] = set()
    for start, end, slug in candidates:
        if not multi and accepted:
            break
        if slug in used_slugs:
            continue
        if any(not (end <= a_start or start >= a_end) for a_start, a_end, _ in accepted):
            continue
        accepted.append((start, end, slug))
        used_slugs.add(slug)
    accepted.sort(key=lambda x: x[0])
    out: list[Product] = []
    for _, _, slug in accepted:
        if slug in by_slug:
            out.append(by_slug[slug])
    return out


def match_product(text: str, products: list[Product]) -> Product | None:
    res = match_products(text, products, multi=False)
    return res[0] if res else None


def blank_product_mentions(text: str, products: list[Product]) -> str:
    """Remove matched product aliases from text (so their feature words don't skew search filters)."""
    if not text:
        return text
    table = _alias_table(products)
    candidates: list[tuple[int, int, str]] = []
    for alias, slug in table:
        pat = re.compile(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])")
        for m in pat.finditer(text):
            candidates.append((m.start(), m.end(), slug))
    candidates.sort(key=lambda x: (-(x[1] - x[0]), x[0]))
    accepted: list[tuple[int, int]] = []
    used_slugs: set[str] = set()
    for start, end, slug in candidates:
        if slug in used_slugs:
            continue
        if any(not (end <= a or start >= b) for a, b in accepted):
            continue
        accepted.append((start, end))
        used_slugs.add(slug)
    chars = list(text)
    for start, end in accepted:
        for i in range(start, end):
            chars[i] = " "
    return re.sub(r"\s+", " ", "".join(chars)).strip()


def detect_features(text: str) -> set[str]:
    feats: set[str] = set()
    for name, pat in FEATURE_PATTERNS:
        if re.search(pat, text):
            feats.add(name)
    if "gold" in feats and "rose gold" in feats:
        # "rose gold" shouldn't also demand generic gold unless "gold" appears separately.
        feats.discard("gold")
    return feats


def detect_occasions(text: str) -> list[str]:
    out = []
    for occ, pat in _OCCASION_MAP:
        if re.search(pat, text):
            out.append(occ)
    return out


def detect_gender(text: str) -> tuple[str | None, bool]:
    """Return (gender, is_gift). Relationship words count as gift hints."""
    is_gift = bool(re.search(GIFT_WORDS, text))
    men = re.search(MEN_WORDS, text)
    women = re.search(WOMEN_WORDS, text)
    unisex = re.search(UNISEX_WORDS, text)
    gender: str | None = None
    if men and women:
        # "gift for husband and wife" -> couple -> unisex; otherwise earliest word wins.
        gender = "Unisex"
    elif men:
        gender = "Men"
    elif women:
        gender = "Women"
    elif unisex:
        gender = "Unisex"
    if men or women:
        is_gift = is_gift or bool(re.search(r"\bfor\b|\bke liye\b|\bliye\b|\bjonno\b|\bgiye\b", text)) and any(
            w in text for w in ("father", "dad", "papa", "husband", "brother", "son", "boyfriend", "mother", "mom",
                                "wife", "sister", "daughter", "girlfriend")
        )
    return gender, is_gift


def is_cancel(text: str) -> bool:
    t = text.strip()
    return bool(_CANCEL_RE.search(t)) and len(t.split()) <= 6


def is_confirm(text: str) -> bool:
    t = text.strip()
    if _CANCEL_RE.search(t) and not re.search(r"\b(confirm|order koro|place)\b", t):
        return False
    return bool(_CONFIRM_RE.search(t))


def parse_quantity(text: str) -> int | None:
    """Find an explicit quantity cue ('qty 2', 'x2', '2 pieces')."""
    m = re.search(r"\b(?:qty|quantity|quantities)\s*(?:to|of|=|:)?\s*(\d+)\b", text)
    if m:
        return max(1, min(10, int(m.group(1))))
    m = re.search(r"\b(?:x|×)\s*(\d+)\b|\b(\d+)\s*(?:x|×)\b", text)
    if m:
        return max(1, min(10, int(m.group(1) or m.group(2))))
    m = re.search(r"\b(\d+)\s*(?:pieces?|units?|pcs|nos)\b", text)
    if m:
        return max(1, min(10, int(m.group(1))))
    m = re.search(r"\b(\d+)\s+(?:of\s+)?(?:the\s+)?(?:watch|piece)", text)
    if m:
        return max(1, min(10, int(m.group(1))))
    for word, n in QUANTITY_WORDS.items():
        if re.search(rf"\b(?:qty|quantity|x)\s*{word}\b", text):
            return n
    m = re.search(r"\b(?:add|buy|order|need|want|chahiye)\s+(\d+)\b", text)
    if m:
        return max(1, min(10, int(m.group(1))))
    return None


def extract_payment(text: str) -> str | None:
    t = text.lower()
    if re.search(r"\b(cod|cash on delivery|cash)\b", t):
        return "Cash on Delivery"
    if re.search(r"\b(card|credit|debit|visa|mastercard|amex|rupay)\b", t):
        return "Credit / Debit Card"
    if re.search(r"\b(upi|gpay|google pay|phonepe|phone pe|paytm|wallet|mobile wallet|net ?banking)\b", t):
        return "UPI / Mobile Wallet"
    if re.fullmatch(r"\s*[123]\s*", t):
        return {"1": "Cash on Delivery", "2": "Credit / Debit Card", "3": "UPI / Mobile Wallet"}[t.strip()]
    return None


def _title(s: str) -> str:
    return " ".join(w.capitalize() if not w.startswith("'") else w for w in s.split())


_NAME_LABEL = re.compile(
    r"(?:my name is|name is|name\s*[:\-]|i am|i'm|this is|amar naam|amar nam|naam)\s+"
    r"([a-z][a-z.'\-]*(?:\s+[a-z][a-z.'\-]*){0,3}?)(?=\s*(?:,|\.|;|\band\b|\bphone\b|\bmobile\b|\baddress\b|\bcity\b|\bpin\b|\bpincode\b|\b[6-9]\d{9}\b|\b(?:cod|card|upi|cash)\b|$))"
)
_ADDR_LABEL = re.compile(
    r"(?:address(?: is)?\s*[:\-]?|ship to|deliver to|deliver at|address)\s+"
    r"(.+?)(?=\s*(?:,\s*)?(?:city\b|pin\b|pincode\b|zip\b|\b[6-9]\d{9}\b|\b(?:cod|card|upi|cash on delivery)\b|$))"
)
_CITY_LABEL = re.compile(
    r"(?:\bcity(?: is)?\s*[:\-]?|\bfrom\b|\bstaying in\b|\bstay in\b|\blive in\b|\bliving in\b)\s*"
    r"([a-z][a-z.'\-]*(?:\s+[a-z][a-z.'\-]*){0,2}?)(?=\s*(?:,|\.|;|\band\b|\bpin\b|\bpincode\b|\bzip\b|\b[6-9]\d{9}\b|\b(?:cod|card|upi|cash)\b|$))"
)
_PIN_LABEL = re.compile(r"(?:pin\s*code|pincode|pin\s*[:\-]|zip(?:\s*code)?\s*[:\-]?|pin)\s*[:\-]?\s*(\d{6})\b")
_PHONE_ANY = re.compile(r"(?:\+?91[\s\-]?|0)?([6-9]\d{9})\b")


_ADDRESS_WORD_RE = re.compile(
    r"\b(?:flat|floor|house|home|road|rd|street|st|lane|ln|nagar|sector|block|blk|building|bldg|"
    r"apt|apartment|tower|wing|plot|shop|near|opp|opposite|colony|enclave|vihar|phase|cross|marg|"
    r"chowk|bazaar|bazar|market|complex|residency|heights|garden|gardens|park|society|room|rm|door|no)\b"
)


def _looks_like_city(value: str) -> bool:
    """Reject address fragments (e.g. 'Flat 4B') when guessing a city from a comma-split message."""
    v = (value or "").strip(" .-")
    if len(v) < 2 or not re.search(r"[a-z]{2,}", v) or re.search(r"\d", v):
        return False
    if _ADDRESS_WORD_RE.search(v.lower()):
        return False
    return True


def extract_checkout_fields(raw: str) -> dict[str, str]:
    """Best-effort prefill from a free-form message like 'checkout Rahul, 9876543210, 12 MG Road, Pune, 411001, cod'."""
    t = strip_punct_lower(raw)
    out: dict[str, str] = {}
    payment = extract_payment(t)
    if payment:
        out["payment"] = payment
    phone_m = _PHONE_ANY.search(t)
    if phone_m:
        out["phone"] = phone_m.group(1)
    pin_m = _PIN_LABEL.search(t)
    if pin_m:
        out["pincode"] = pin_m.group(1)
    name_m = _NAME_LABEL.search(t)
    if name_m:
        name = name_m.group(1).strip(" .-")
        name = re.sub(r"\b(?:and|phone|mobile|address|city|pin|pincode|cod|card|upi|cash)\b.*$", "", name).strip()
        if len(name) >= 2 and not name in {"ready", "placing", "going", "here", "back"}:
            out["name"] = _title(name)
    addr_m = _ADDR_LABEL.search(t)
    if addr_m:
        addr = addr_m.group(1)
        addr = re.split(r",?\s*\b(?:city|pin|pincode|phone|mobile|cod|card|upi|cash on delivery)\b|\b[6-9]\d{9}\b", addr)[0]
        addr = addr.strip(" ,.-")
        if len(addr) >= 5:
            out["address"] = addr.title()
    city_m = _CITY_LABEL.search(t)
    if city_m:
        city = city_m.group(1).strip(" ,.-")
        city = re.sub(r"\b(?:and|pin|pincode|phone|mobile|cod|card|upi|cash)\b.*$", "", city).strip()
        if len(city) >= 2 and city not in {"the", "a", "my", "here", "there"}:
            out["city"] = _title(city)

    # Comma-structured fallback: "checkout Rahul Sharma, 9876543210, 12 MG Road, Bengaluru, pin 560038, cod"
    if any(k not in out for k in ("name", "address", "city")) and "," in t:
        parts = [p.strip(" .-") for p in t.split(",") if p.strip(" .-")]
        rest: list[str] = []
        for part in parts:
            low = part.lower()
            if re.fullmatch(r"(?:\+?91\s?)?[6-9]\d{9}|(?:\+?91\s?)?[6-9]\d{4}\s?\d{5}", low) or re.search(r"\b[6-9]\d{9}\b", low):
                if "phone" not in out:
                    m = re.search(r"[6-9]\d{9}", re.sub(r"\s+", "", low))
                    if m:
                        out["phone"] = m.group(0)
                continue
            if re.search(r"\b(?:cod|cash on delivery|cash|card|upi|gpay|phonepe|paytm|wallet)\b", low) and len(low.split()) <= 5:
                if "payment" not in out:
                    p = extract_payment(low)
                    if p:
                        out["payment"] = p
                continue
            pin_m2 = re.search(r"\b(?:pin\s*code|pincode|pin|zip)\s*[:\-]?\s*(\d{6})\b", low)
            if pin_m2:
                out.setdefault("pincode", pin_m2.group(1))
                leftover = re.sub(r"\b(?:pin\s*code|pincode|pin|zip)\s*[:\-]?\s*\d{6}\b", "", low).strip(" .-")
                if leftover and len(re.findall(r"[a-z]{2,}", leftover)) and "city" not in out:
                    rest.append(leftover)
                continue
            if re.fullmatch(r"\d{6}", low):
                out.setdefault("pincode", low)
                continue
            rest.append(part)
        if rest:
            first = re.sub(
                r"^(?:checkout|check out|place(?: my| the)? order|order koro|order korun|order kore dao|order|"
                r"buy now|buy|start checkout|checkout koro|checkout korun|kini|kinbo)\b[\s,:\-]*",
                "", rest[0], flags=re.I,
            ).strip(" .-")
            if first and "name" not in out and re.search(r"[a-z]{2,}", first) and not re.search(r"\d", first):
                out["name"] = _title(first)
                rest = rest[1:]
            elif not first:
                rest = rest[1:]
        if rest:
            if len(rest) == 1:
                if "city" not in out and _looks_like_city(rest[0]):
                    out["city"] = _title(rest[0])
            else:
                if "city" not in out and _looks_like_city(rest[-1]):
                    out["city"] = _title(rest[-1])
                    addr_parts = rest[:-1]
                else:
                    addr_parts = rest
                addr = ", ".join(addr_parts)
                if "address" not in out and len(addr) >= 5:
                    out["address"] = addr.title()
    return out


def clean_name(raw: str) -> str | None:
    t = strip_punct_lower(raw).strip(" .,!-")
    t = re.sub(r"^(?:hi+|hey+|hello+|namaste|namaskar)\b[\s,!.\-]*", "", t)
    t = re.sub(r"^(?:my name is|name is|name|i am|i'm|this is|amar naam|naam|myself)\s+", "", t)
    t = re.sub(r"\s*\b(?:here|speaking|bolchi)\b\s*$", "", t).strip(" .,!-")
    # If the shopper sent more details in one message, the name ends before the next field.
    t = re.split(r"[,;]|\b(?:phone|mobile|contact|address|city|pincode|pin|zip|payment|cod|cash|card|upi|wallet|email)\b", t)[0].strip(" .,!-")
    t = re.sub(r"[^a-z .'\-]", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" .-")
    if len(t) < 2 or not re.search(r"[a-z]{2,}", t):
        return None
    words = t.split()
    if words[0] in QUESTION_WORDS or t in {"cancel", "yes", "no", "ok", "okay", "confirm", "checkout", "order",
                                            "hi", "hello", "hey", "namaste", "thanks", "thank you"}:
        return None
    if len(words) > 5:
        return None
    return _title(t)


def clean_city(raw: str) -> str | None:
    t = strip_punct_lower(raw).strip(" .,!-")
    t = re.sub(r"^(?:city is|city|from|in|at|to)\s+", "", t)
    t = re.sub(r"[^a-z .'\-]", " ", t)
    t = re.sub(r"\s+", " ", t).strip(" .-")
    if len(t) < 2 or not re.search(r"[a-z]{2,}", t) or t in {"cancel", "yes", "no", "ok", "okay", "confirm"}:
        return None
    return _title(t)


def clean_address(raw: str) -> str | None:
    t = (raw or "").strip(" .,!-")
    t = re.sub(r"^(?:address is|address|my address is|ship to|deliver to|deliver at)\s*[:\-]?\s*", "", t, flags=re.I)
    if len(re.sub(r"\s+", " ", t).strip()) < 5 or len(re.findall(r"[A-Za-z]", t)) < 4:
        return None
    low = t.lower()
    if low in {"cancel", "yes", "no", "ok", "okay", "confirm"}:
        return None
    return re.sub(r"\s+", " ", t).strip()


def clean_phone(raw: str) -> str | None:
    s = raw or ""
    # 1) The whole reply is just a phone number (optionally with +91 / 0 / spaces / dashes).
    compact = re.sub(r"[\s\-().]", "", s)
    digits = re.sub(r"\D", "", compact)
    if len(digits) in (10, 11, 12) and re.fullmatch(r"(?:0|91)?[6-9]\d{9}", digits):
        return digits[-10:]
    # 2) A phone number embedded in a longer sentence ("phone 9876543210, ..."), not glued to other digits.
    m = re.search(r"(?<!\d)(?:(?:\+?91|0)[\s\-]?)?([6-9]\d{9})(?!\d)", s)
    if m:
        return m.group(1)
    # 3) Spaced grouping ("98765 43210").
    m = re.search(r"(?<!\d)(?:(?:\+?91|0)[\s\-]?)?([6-9]\d{4})[\s\-]?(\d{5})(?!\d)", s)
    if m:
        return m.group(1) + m.group(2)
    return None


def clean_pincode(raw: str) -> str | None:
    digits = re.sub(r"\D", "", (raw or ""))
    if re.fullmatch(r"\d{6}", digits):
        return digits
    return None
