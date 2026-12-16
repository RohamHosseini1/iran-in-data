"""Public chart descriptions, in the voice of a statistics agency.

Each sentence is built from the series the page opens on: what kind of measure
it is, that series' own unit, and the publishers present in the file. Registry
notes are never copied. Titles are not lowercased.
"""
import csv
import os
import re

CHARTS_DIR = "data/charts"

_CODE_RE = re.compile(r"\b[A-Z]{1,6}(?:[._][A-Z0-9]{2,})+\b|__[A-Za-z0-9]")
_SNAKE_RE = re.compile(r"[A-Za-z]{2,}[_-][A-Za-z0-9_]{3,}")
_DATE_IN_TITLE = re.compile(
    r"\s*[\(（]\s*\d{4}(?:[-/]\d{2}(?:[-/]\d{2})?)?\s*(?:to|–|—|تا)\s*\d{4}(?:[-/]\d{2}(?:[-/]\d{2})?)?\s*[\)）]\s*$"
)

_UNIT_EN = {
    "ha": "hectares", "t": "tonnes", "kg/ha": "kilograms per hectare",
    "1000 t": "thousands of tonnes", "1000 no": "thousands", "1000 an": "thousands of animals",
    "rials per us$": "rials per US dollar", "rial per usd": "rials per US dollar",
    "lcu per us$": "local currency per US dollar",
    "irr per coin": "rials per coin", "rial per coin": "rials per coin",
    "percent": "percent", "%": "percent", "percent of total": "percent of the total",
    "percent/year": "percent per year", "% avg annual": "percent per year",
    "years": "years", "year": "years", "usd": "US dollars", "current us$": "current US dollars",
    "persons": "people", "people": "people", "aircraft": "aircraft",
    "destinations": "destinations", "count": "a count", "no": "a count",
    "twh": "terawatt-hours", "an": "animals", "kg/an": "kilograms per animal",
    "g/an": "grams per animal", "rials": "rials", "billion rials": "billions of rials",
    "million rials": "millions of rials", "billion_irr": "billions of rials",
    "metric tons": "metric tons", "metric tons, gross weight": "metric tons",
    "1000 metric tons": "thousands of metric tons", "thousand metric tons": "thousands of metric tons",
    "million usd": "millions of US dollars", "us dollar millions": "millions of US dollars",
    "usd million": "millions of US dollars", "billion usd": "billions of US dollars",
    "usd billion": "billions of US dollars", "kcal/cap/d": "kilocalories per person per day",
    "kg/cap": "kilograms per person", "index": "an index number", "ratio": "a ratio",
    "barrels/day": "barrels per day", "million barrels/day": "millions of barrels per day",
    "million barrels": "millions of barrels", "thousand barrels per day": "thousands of barrels per day",
    "million cubic meters": "millions of cubic metres", "tons": "tons", "kilograms": "kilograms",
    "acres": "acres", "gbp": "pounds sterling", "date": "a date", "event": "events",
    "million": "millions", "millions": "millions", "fat-equivalent tons": "fat-equivalent tons",
    "usd/year": "US dollars per year", "usd/month": "US dollars per month",
    "usd/barrel": "US dollars per barrel", "million usd/year": "millions of US dollars per year",
    "thousand 42-gallon barrels": "thousands of barrels",
}
_UNIT_FA = {
    "ha": "هکتار", "t": "تن", "kg/ha": "کیلوگرم در هکتار",
    "1000 t": "هزار تن", "1000 no": "هزار عدد", "1000 an": "هزار رأس",
    "rials per us$": "ریال برای هر دلار", "rial per usd": "ریال برای هر دلار",
    "lcu per us$": "پول ملی برای هر دلار",
    "irr per coin": "ریال برای هر سکه", "rial per coin": "ریال برای هر سکه",
    "percent": "درصد", "%": "درصد", "percent of total": "درصد از کل",
    "percent/year": "درصد در سال", "% avg annual": "درصد در سال",
    "years": "سال", "year": "سال", "usd": "دلار", "current us$": "دلار جاری",
    "persons": "نفر", "people": "نفر", "aircraft": "فروند",
    "destinations": "مقصد", "count": "شمارش", "no": "عدد",
    "twh": "تراوات‌ساعت", "an": "رأس", "kg/an": "کیلوگرم برای هر رأس",
    "g/an": "گرم برای هر رأس", "rials": "ریال", "billion rials": "میلیارد ریال",
    "million rials": "میلیون ریال", "billion_irr": "میلیارد ریال",
    "metric tons": "تن", "metric tons, gross weight": "تن",
    "1000 metric tons": "هزار تن", "thousand metric tons": "هزار تن",
    "million usd": "میلیون دلار", "us dollar millions": "میلیون دلار",
    "usd million": "میلیون دلار", "billion usd": "میلیارد دلار",
    "usd billion": "میلیارد دلار", "kcal/cap/d": "کیلوکالری برای هر نفر در روز",
    "kg/cap": "کیلوگرم برای هر نفر", "index": "نمایه", "ratio": "نسبت",
    "barrels/day": "بشکه در روز", "million barrels/day": "میلیون بشکه در روز",
    "million barrels": "میلیون بشکه", "thousand barrels per day": "هزار بشکه در روز",
    "million cubic meters": "میلیون متر مکعب", "tons": "تن", "kilograms": "کیلوگرم",
    "acres": "ایکر", "gbp": "پوند", "date": "تاریخ", "event": "رویداد",
    "million": "میلیون", "millions": "میلیون", "fat-equivalent tons": "تن معادل چربی",
    "usd/year": "دلار در سال", "usd/month": "دلار در ماه",
    "usd/barrel": "دلار برای هر بشکه", "million usd/year": "میلیون دلار در سال",
    "thousand 42-gallon barrels": "هزار بشکه",
}
_FA_LABELS = {
    "area harvested": "سطح برداشت",
    "yield": "عملکرد",
    "production": "تولید",
    "import quantity": "مقدار واردات",
    "export quantity": "مقدار صادرات",
    "producer price index": "شاخص قیمت تولیدکننده",
}

# Same publishers as web/src/lib/charts/source-label.ts. Computed rows are not publishers.
_PUBLISHERS = [
    (re.compile(r"tgju"), "the Tehran gold and currency exchange (TGJU)", "شبکه اطلاع‌رسانی طلا و ارز"),
    (re.compile(r"navasan"), "Navasan", "نوسان"),
    (re.compile(r"bahmani"), "Bahmani-Oskooee", "بهمنی اسکوئی"),
    (re.compile(r"(^|[^a-z])imf([^a-z]|$)|(^|[^a-z])ifs([^a-z]|$)|weo"), "the International Monetary Fund", "صندوق بین‌المللی پول"),
    (re.compile(r"wdi|worldbank|world[- ]bank|(^|[^a-z])wb\d|gfdd"), "the World Bank", "بانک جهانی"),
    (re.compile(r"(^|[^a-z])fao"), "the Food and Agriculture Organization", "سازمان خواربار و کشاورزی ملل متحد"),
    (re.compile(r"wid\.world|(^|[^a-z])wid([^a-z]|$)"), "the World Inequality Database", "پایگاه نابرابری جهان"),
    (re.compile(r"owid"), "Our World in Data", "دنیای ما در داده"),
    (re.compile(r"(^|[^a-z])cbi([^a-z]|$)"), "the Central Bank of Iran", "بانک مرکزی ایران"),
    (re.compile(r"(^|[^a-z])sci([^a-z]|$)|(^|[^a-z])amar([^a-z]|$)"), "the Statistical Centre of Iran", "مرکز آمار ایران"),
    (re.compile(r"opec"), "OPEC", "اوپک"),
    (re.compile(r"usgs"), "the US Geological Survey", "سازمان زمین‌شناسی آمریکا"),
    (re.compile(r"pahlavi"), "Pahlavi-era statistical publications", "آمارنامه‌های دوره پهلوی"),
    (re.compile(r"(^|[^a-z])cia([^a-z]|$)"), "the US Central Intelligence Agency", "سازمان اطلاعات مرکزی آمریکا"),
    (re.compile(r"bimeh"), "Central Insurance of Iran", "بیمه مرکزی ایران"),
    (re.compile(r"frus"), "the Foreign Relations of the United States series", "مجموعه روابط خارجی ایالات متحده"),
    (re.compile(r"unctad"), "the UN Conference on Trade and Development", "کنفرانس تجارت و توسعه ملل متحد"),
    (re.compile(r"imidro"), "IMIDRO", "ایمیدرو"),
    (re.compile(r"gastat"), "the Saudi General Authority for Statistics", "اداره کل آمار عربستان"),
    (re.compile(r"bcra"), "the Central Bank of Argentina", "بانک مرکزی آرژانتین"),
    (re.compile(r"banco-espana|banco de espa"), "the Bank of Spain", "بانک اسپانیا"),
    (re.compile(r"ussr|narodnoe"), "Soviet and Russian statistical yearbooks", "سالنامه‌های آماری شوروی و روسیه"),
    (re.compile(r"(^|[^a-z])mimt([^a-z]|$)"), "the Ministry of Industry, Mine and Trade", "وزارت صنعت، معدن و تجارت"),
    (re.compile(r"iran-data-portal"), "the Iran Data Portal", "درگاه داده‌های ایران"),
    (re.compile(r"iranica|encyclopaedia iranica"), "Encyclopaedia Iranica", "دانشنامه ایرانیکا"),
    (re.compile(r"unesco"), "UNESCO", "یونسکو"),
    (re.compile(r"(^|[^a-z])wto([^a-z]|$)"), "the World Trade Organization", "سازمان تجارت جهانی"),
    (re.compile(r"(^|[^a-z])eia([^a-z]|$)"), "the US Energy Information Administration", "اداره اطلاعات انرژی آمریکا"),
    (re.compile(r"oica"), "the International Organization of Motor Vehicle Manufacturers", "سازمان بین‌المللی سازندگان خودرو"),
    (re.compile(r"usaid"), "USAID", "آژانس توسعه بین‌المللی آمریکا"),
    (re.compile(r"usbm|bureau of mines"), "the US Bureau of Mines", "اداره معادن آمریکا"),
    (re.compile(r"majlis"), "the Majlis", "مجلس"),
    (re.compile(r"plan-budget|plan and budget"), "the Plan and Budget Organization", "سازمان برنامه و بودجه"),
    (re.compile(r"ports-maritime|ports and maritime"), "the Ports and Maritime Organization", "سازمان بنادر و دریانوردی"),
    (re.compile(r"iccima"), "the Iran Chamber of Commerce", "اتاق بازرگانی ایران"),
    (re.compile(r"eumofa"), "the European Market Observatory for Fisheries and Aquaculture", "رصدخانه بازار شیلات اتحادیه اروپا"),
    (re.compile(r"cadivi|cencoex|dicom"), "Venezuelan official exchange regimes", "نهادهای رسمی ارزی ونزوئلا"),
]


def strip_dates(title):
    return _DATE_IN_TITLE.sub("", (title or "").strip()).strip().rstrip(".")


def _join(items, conj="and"):
    items = [i for i in items if i]
    if not items:
        return ""
    if len(items) == 1:
        return items[0]
    if len(items) == 2:
        return items[0] + (" و " if conj != "and" else " and ") + items[1]
    if conj == "and":
        return ", ".join(items[:-1]) + ", and " + items[-1]
    return "، ".join(items[:-1]) + " و " + items[-1]


def _cap(text):
    if not text:
        return text
    return text[0].upper() + text[1:]


def _core_unit(raw):
    text = (raw or "").strip()
    if re.fullmatch(r"[（(][^)）]+[)）]", text):
        text = text[1:-1].strip()
    text = re.sub(r"\s*[（(][^)）]*[)）]", "", text).strip()
    return text


def _unit_word(raw, fa, iran_only):
    core = _core_unit(raw)
    key = core.lower()
    if key in ("lcu", "slc", "domestic currency"):
        if iran_only:
            return "ریال" if fa else "rials"
        return "پول ملی" if fa else "local currency"
    table = _UNIT_FA if fa else _UNIT_EN
    if key in table:
        return table[key]
    match = re.fullmatch(r"constant (\d{4}) us\$", key)
    if match:
        year = match.group(1)
        return f"دلار ثابت {year}" if fa else f"constant {year} US dollars"
    if key.startswith("index"):
        base = key[5:].lstrip(" ,")
        if fa:
            if base and not re.search(r"[A-Za-z]", base):
                return f"نمایه، {base}"
            return "نمایه"
        if base:
            return f"an index ({core[5:].lstrip(' ,')})"
        return "an index number"
    if fa:
        return ""
    if _SNAKE_RE.search(core) or _CODE_RE.search(core):
        return ""
    if re.fullmatch(r"[A-Za-z0-9%$/._-]{1,8}", core):
        return ""
    return core.replace("/", " per ")


def _implied_unit(unit, label):
    """The unit column when it is filled, otherwise the unit written in the label."""
    if (unit or "").strip():
        return unit.strip()
    text = label or ""
    groups = re.findall(r"\(([^)]*)\)", text)
    for group in reversed(groups):
        match = re.search(r"constant\s+(\d{4})\s+US\$", group, re.I)
        if match:
            return f"constant {match.group(1)} US$"
        if re.search(r"%|percent", group, re.I):
            return "percent"
        if re.search(r"\bLCU\b", group, re.I) and re.search(r"US\$|USD", group, re.I):
            return "LCU per US$"
        if re.search(r"\bLCU\b", group, re.I):
            return "LCU"
        if re.search(r"current\s+US\$|current\s+USD", group, re.I):
            return "current US$"
        if re.search(r"=\s*100", group):
            return "index"
    if re.search(r"million\s+irr|million\s+rials", text, re.I):
        return "million rials"
    return ""


def _family(unit):
    key = _core_unit(unit).lower()
    if key in ("ha", "hectares", "acres"):
        return "area"
    if key in ("kg/ha", "kg/an", "g/an"):
        return "yield"
    if key in ("t", "tonnes", "tons", "metric tons", "1000 t", "1000 metric tons", "thousand metric tons", "fat-equivalent tons"):
        return "mass"
    if key in ("persons", "people"):
        return "people"
    if "percent" in key or key in ("%", "ratio"):
        return "percent"
    if key.startswith("index"):
        return "index"
    if any(tok in key for tok in ("usd", "us$", "rial", "lcu", "slc", "gbp", "dollar")):
        return "money"
    if key in ("aircraft", "destinations", "count", "no", "event", "1000 no"):
        return "count"
    return key or "blank"


def _load(dirname):
    variants = []
    seen = set()
    datasets = []
    freq = "annual"
    path = os.path.join(CHARTS_DIR, dirname, "data.csv") if dirname else ""
    try:
        handle = open(path, newline="", encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return variants, datasets, freq
    with handle as f:
        for row in csv.DictReader(f):
            label = (row.get("variant_label") or "").strip()
            unit = (row.get("unit") or "").strip()
            code = (row.get("variant_code") or "").strip()
            source = (row.get("source_dataset") or "").strip()
            period = (row.get("original_period_label") or "").strip()
            if re.match(r"\d{4}[/-]\d{1,2}[/-]\d{1,2}$", period):
                freq = "daily"
            elif re.search(r"january|february|march|april|may|june|july|august|september|october|november|december|farvardin|ordibehesht|khordad|tir|mordad|shahrivar|mehr|aban|azar|dey|bahman|esfand", period, re.I):
                if freq != "daily":
                    freq = "monthly"
            elif freq == "annual" and re.match(r"\d{4}[/-]\d{1,2}$", period):
                freq = "monthly"
            elif freq == "annual" and re.search(r"\b(q[1-4]|quarter)\b", period, re.I):
                freq = "quarterly"
            if source and source not in datasets:
                datasets.append(source)
            if "computed" in f"{label} {unit} {source}".lower():
                continue
            if code in seen:
                continue
            seen.add(code)
            variants.append({"code": code, "label": label, "unit": _implied_unit(unit, label)})
    return variants, datasets, freq


def _pick_primary(variants, title):
    if not variants:
        return None
    title_l = (title or "").lower()

    def blob(v):
        return f"{v['code']} {v['label']}"

    close = next((v for v in variants if v["code"].lower().endswith("_close")), None)
    if close and any(re.search(r"gold|coin|سکه|azadi|emami", blob(v), re.I) for v in variants):
        return close
    if re.search(r"production", title_l):
        prod = next((v for v in variants if re.fullmatch(r"production", v["label"], re.I) or v["code"].lower().endswith(":production")), None)
        if prod:
            return prod
    if re.search(r"\byield\b", title_l):
        found = next((v for v in variants if re.fullmatch(r"yield", v["label"], re.I)), None)
        if found:
            return found
    if re.search(r"percent|share|%", title_l):
        zs = next((v for v in variants if v["code"].upper().endswith(".ZS")), None)
        if zs:
            return zs
        pct = next((v for v in variants if v["code"].lower().endswith("_pct") or re.search(r"\bpercent\b", v["unit"], re.I)), None)
        if pct:
            return pct
    gdp = bool(re.search(r"\bgdp\b|gross domestic product", title_l))
    if gdp and not re.search(r"per capita|growth|deflator|share|%", title_l):
        real = next((
            v for v in variants
            if v["code"].upper().endswith("NY.GDP.MKTP.KD")
            or (re.search(r"constant 2015 US\$", f"{v['unit']} {v['label']}", re.I) and re.search(r"gdp", v["label"], re.I))
        ), None)
        if real:
            return real
    if re.search(r"per capita", title_l) and not re.search(r"share|%", title_l):
        cap = next((v for v in variants if re.search(r"\.KD$", v["code"], re.I) and not re.search(r"\.ZG$", v["code"], re.I)), None)
        if cap:
            return cap
    parallel = next((
        v for v in variants
        if re.search(r"parallel|black[\s_-]?market|بازار\s*آزاد", blob(v), re.I)
        and not re.search(r"_(open|high|low)$|change_", v["code"], re.I)
    ), None)
    if parallel:
        return parallel
    if not re.search(r"percent|share|%", title_l):
        level = next((v for v in variants if not re.search(r"%|percent|share of", f"{v['unit']} {v['label']}", re.I)), None)
        share = next((v for v in variants if re.search(r"%|percent|share of", f"{v['unit']} {v['label']}", re.I)), None)
        if level and share:
            return level
    return variants[0]


def _kind(title, lead):
    title_l = (title or "").lower()
    code = lead["code"]
    unit = lead["unit"].lower()
    label = lead["label"].lower()
    blob = f"{title_l} {code.lower()} {unit} {label}"
    if re.search(r"exchange rate", title_l):
        return "fx"
    if re.search(r"\byield\b", title_l) or re.fullmatch(r"yield", lead["label"], re.I):
        return "yield"
    if re.search(r"area harvested", title_l) or re.fullmatch(r"area harvested", lead["label"], re.I):
        return "area"
    if re.search(r"production", title_l) or code.lower().endswith(":production"):
        return "quantity"
    if code.upper().endswith(".ZG") or re.search(r"\bgrowth\b", title_l):
        return "growth"
    if re.search(r"per capita|per person", title_l):
        return "per_capita"
    if re.search(r"\bprice\b", title_l) or re.search(r"\bprice\b", label):
        return "price"
    if re.search(r"\bindex\b", blob) and "usd" not in unit and "us$" not in unit:
        return "index"
    if re.search(r"\bratio\b", title_l):
        return "ratio"
    if re.search(r"\brate\b", title_l) and re.search(r"percent|%|\.zs$", blob):
        return "rate"
    if re.search(r"percent|share|%|\.zs$", blob):
        return "share"
    if _family(lead["unit"]) == "people":
        return "people"
    if _family(lead["unit"]) == "money":
        return "money"
    if _family(lead["unit"]) == "area":
        return "area"
    if _family(lead["unit"]) == "mass":
        return "quantity"
    return "level"


def _heterogeneous(variants):
    families = {_family(v["unit"]) for v in variants if _family(v["unit"]) not in ("blank",)}
    if families <= {"area", "yield", "mass"}:
        return False
    if families <= {"money", "index", "percent"}:
        return False
    return len(families) >= 3


def _publishers(datasets):
    en, fa = [], []
    for raw in datasets:
        low = (raw or "").lower()
        if not low or "computed" in low:
            continue
        for pattern, en_name, fa_name in _PUBLISHERS:
            if pattern.search(low):
                if en_name not in en:
                    en.append(en_name)
                    fa.append(fa_name)
    return en, fa


def _year_bits(year_range):
    if not isinstance(year_range, (list, tuple)) or len(year_range) < 2:
        return "", ""
    start, end = str(year_range[0] or ""), str(year_range[1] or "")
    if not start or not end:
        return "", ""
    if start == end:
        return start, start
    return f"{start} to {end}", f"از {start} تا {end}"


def _where(countries):
    if countries == ["IRN"]:
        return "Iran", "ایران"
    if countries:
        return "Iran and the comparison countries shown here", "ایران و کشورهای مقایسه‌ای همین نمودار"
    return "", ""


def _clean_label(label):
    text = re.sub(r"\s*\([^)]*\)", "", label or "")
    text = _CODE_RE.sub("", text)
    text = re.sub(r"\s+", " ", text).strip(" ,")
    if not text or _SNAKE_RE.search(text):
        return ""
    return text


def _fa_label(label):
    key = (label or "").strip().lower()
    if key in _FA_LABELS:
        return _FA_LABELS[key]
    for stem, fa in _FA_LABELS.items():
        if key.startswith(stem):
            return fa
    return ""


def _others(variants, lead, title, iran_only):
    """Companion series, as (english phrase, persian phrase) pairs. Persian is empty when the label would stay in English."""
    labeled = []
    bare_units_en = []
    bare_units_fa = []
    lead_en = _unit_word(lead["unit"], False, iran_only)
    lead_fa = _unit_word(lead["unit"], True, iran_only)
    seen_en = {lead_en} if lead_en else set()
    seen_fa = {lead_fa} if lead_fa else set()
    title_l = (title or "").lower()
    for variant in variants:
        if variant["code"] == lead["code"]:
            continue
        label = _clean_label(variant["label"])
        unit_en = _unit_word(variant["unit"], False, iran_only)
        unit_fa = _unit_word(variant["unit"], True, iran_only)
        if label and label.lower() not in title_l and len(labeled) < 2:
            fa_name = _fa_label(label)
            en_phrase = label if (not unit_en or "index" in unit_en) else f"{label}, in {unit_en}"
            fa_phrase = ""
            if fa_name and unit_fa and unit_fa != "نمایه":
                fa_phrase = f"{fa_name} به {unit_fa}"
            elif fa_name:
                fa_phrase = fa_name
            elif unit_fa and unit_fa not in seen_fa:
                fa_phrase = unit_fa
            labeled.append((en_phrase, fa_phrase))
            if unit_en:
                seen_en.add(unit_en)
            if unit_fa:
                seen_fa.add(unit_fa)
            continue
        if unit_en and unit_en not in seen_en and unit_en not in bare_units_en and len(bare_units_en) < 4:
            bare_units_en.append(unit_en)
            seen_en.add(unit_en)
        if unit_fa and unit_fa not in seen_fa and unit_fa not in bare_units_fa and len(bare_units_fa) < 4:
            bare_units_fa.append(unit_fa)
            seen_fa.add(unit_fa)
    return labeled, bare_units_en, bare_units_fa


def _opening_en(kind, title, unit, freq):
    said = bool(unit) and unit.lower() not in (title or "").lower() and not (unit == "percent" and "%" in (title or ""))
    if kind == "index" and unit and "index" in unit:
        said = False
    tail = f", in {unit}" if said else ""
    change = "the previous year" if freq == "annual" else "the previous period"
    if kind == "index" and unit and unit.startswith("an index ("):
        return f"{title} is {unit}."
    forms = {
        "quantity": f"{title} is the quantity produced{tail}.",
        "area": f"{title} is an area{tail}.",
        "yield": f"{title} is a yield{tail}.",
        "growth": f"{title} is the change from {change}{tail}.",
        "share": f"{title} is a share of the total{tail}.",
        "rate": f"{title} is a rate{tail}.",
        "ratio": f"{title} is a ratio{tail}.",
        "index": f"{title} is an index{tail}.",
        "per_capita": f"{title} is measured per person{tail}.",
        "price": f"{title} is a price{tail}.",
        "people": f"{title} counts people{tail}.",
        "fx": f"{title} is an exchange rate{tail}.",
        "money": f"{title} is a money value{tail}.",
        "level": f"{title} is shown as a level{tail}.",
    }
    return forms[kind]


def _opening_fa(kind, title, unit, freq):
    change = "سال پیش" if freq == "annual" else "دوره پیش"
    with_unit = f" و به {unit} بیان می‌شود" if unit else ""
    as_unit = f" به {unit}" if unit else ""
    forms = {
        "quantity": f"{title} مقدار تولید را{as_unit} نشان می‌دهد." if unit else f"{title} مقدار تولید را نشان می‌دهد.",
        "area": f"{title} یک سطح است{with_unit}.",
        "yield": f"{title} عملکرد را{as_unit} نشان می‌دهد." if unit else f"{title} عملکرد را نشان می‌دهد.",
        "growth": f"{title} تغییر نسبت به {change} را{as_unit} نشان می‌دهد." if unit else f"{title} تغییر نسبت به {change} را نشان می‌دهد.",
        "share": f"{title} سهمی از کل است{with_unit}.",
        "rate": f"{title} یک نرخ است{with_unit}.",
        "ratio": f"{title} یک نسبت است{with_unit}.",
        "index": f"{title} یک نمایه است." if not unit or unit == "نمایه" else f"{title} یک نمایه است{with_unit}.",
        "per_capita": f"{title} به ازای هر نفر حساب شده است{with_unit}.",
        "price": f"{title} یک قیمت است{with_unit}.",
        "people": f"{title} شمار افراد را نشان می‌دهد.",
        "fx": f"{title} یک نرخ ارز است{with_unit}.",
        "money": f"{title} یک مبلغ است{with_unit}.",
        "level": f"{title} سطح این سری را{as_unit} نشان می‌دهد." if unit else f"{title} سطح این سری را نشان می‌دهد.",
    }
    return forms[kind]


def _also_en(labeled, bare):
    named = [pair[0] for pair in labeled]
    if not named and not bare:
        return ""
    if named and bare:
        return f"{_join(named)}, and series in {_join(bare)}, are separate series on the same page."
    if len(named) == 1:
        return f"{named[0]} is a separate series on the same page."
    if len(named) == 2:
        return f"{named[0]}, and {named[1]}, are separate series on the same page."
    if named:
        return f"{_join(named)} are separate series on the same page."
    return f"Other series on the page are in {_join(bare)}."


def _also_fa(labeled, bare):
    phrases = [pair[1] for pair in labeled if pair[1]]
    phrases.extend(bare)
    if not phrases:
        return ""
    return f"{_join(phrases, 'و')} سری‌های جداگانه‌ای در همین صفحه هستند."


def _publish_en(pubs, freq, years, where):
    freq_l = {"daily": "daily", "monthly": "monthly", "quarterly": "quarterly", "annual": "annual"}[freq]
    span = f" from {years}" if years else ""
    cover = f" for {where}" if where else ""
    if len(pubs) == 1:
        return f"{_cap(pubs[0])} publishes the {freq_l} figures{span}{cover}."
    if len(pubs) > 1:
        named = pubs[:4]
        extra = " and other sources on this page" if len(pubs) > 4 else ""
        return f"The figures come from {_join(named)}{extra}. They are {freq_l}{span}{cover}."
    if where:
        return f"The {freq_l} figures{span} cover {where}."
    if years:
        return f"The {freq_l} figures run from {years}."
    return f"The figures are {freq_l}."


def _publish_fa(pubs, freq, years, where):
    freq_l = {"daily": "روزانه", "monthly": "ماهانه", "quarterly": "فصلی", "annual": "سالانه"}[freq]
    span = f"، {years}" if years else ""
    place = f" برای {where}" if where else ""
    if len(pubs) == 1:
        return f"{pubs[0]} ارقام {freq_l} را{span}{place} منتشر می‌کند."
    if len(pubs) > 1:
        named = pubs[:4]
        extra = " و منابع دیگری که در سطر منبع آمده است" if len(pubs) > 4 else ""
        where_bit = f" و {where} را در بر می‌گیرد" if where else ""
        return f"ارقام از {_join(named, 'و')}{extra} آمده است. این رقم‌ها {freq_l} است{span}{where_bit}."
    where_bit = f" و {where} را در بر می‌گیرد" if where else ""
    return f"این رقم‌ها {freq_l} است{span}{where_bit}."


def _special(chart_id, year_range):
    years, years_fa = _year_bits(year_range)
    span = years or ""
    span_fa = years_fa or ""
    if chart_id == "fx__official_vs_parallel_gap_irn":
        return (
            "The price of one US dollar in Iranian rials on the free market and at the "
            "official rate, and the percentage premium of the free-market rate over the "
            "official rate. The daily free-market series from 2011 is the closing rate "
            "from the Tehran gold and currency exchange (TGJU). The official rate is the "
            "World Bank and International Monetary Fund series, and the free-market rate "
            f"from 1979 to 2010 is the monthly series compiled by Bahmani-Oskooee. Iran, {span}.",
            "قیمت یک دلار آمریکا به ریال در بازار آزاد و به نرخ رسمی، و درصد اختلاف نرخ آزاد "
            "نسبت به نرخ رسمی. سری روزانه بازار آزاد از ۲۰۱۱ قیمت پایانی شبکه اطلاع‌رسانی طلا و ارز است. "
            "نرخ رسمی از بانک جهانی و صندوق بین‌المللی پول است و نرخ آزاد سال‌های ۱۹۷۹ تا ۲۰۱۰ "
            f"سری ماهانه بهمنی اسکوئی است. ایران، {span_fa}.",
        )
    if chart_id == "wdi__NY.GDP.MKTP":
        return (
            "Gross domestic product opens on the real series, in constant 2015 US dollars. "
            "Current US dollars, current rials, constant-price rials, and a separate series "
            "converted at the parallel market rate are on the same page and are not averaged together. "
            f"The World Bank figures are annual, {span}, for Iran and ten other countries. "
            "The parallel-rate series is calculated from rial GDP and the free-market exchange rate.",
            "تولید ناخالص داخلی با سری واقعی باز می‌شود، به دلار ثابت ۲۰۱۵. "
            "دلار جاری، ریال جاری، ریال به قیمت ثابت، و سری جداگانه‌ای که با نرخ بازار آزاد حساب شده "
            "در همین صفحه هستند و با هم میانگین گرفته نمی‌شوند. "
            f"ارقام بانک جهانی سالانه است، {span_fa}، برای ایران و ده کشور دیگر. "
            "سری نرخ بازار آزاد از تولید ناخالص به ریال و نرخ آزاد دلار به دست آمده است.",
        )
    if chart_id == "iran_fx__gold_coin_bahar_azadi_price_daily_2013_2026":
        return (
            "The daily market price of the Bahar Azadi gold coin in rials, as the opening, "
            "high, low, and closing price. Figures are from the Tehran gold and currency "
            f"exchange (TGJU). Iran, {span}.",
            "قیمت روزانه سکه بهار آزادی به ریال، شامل قیمت آغاز، بیشترین، کمترین و پایانی. "
            f"ارقام از شبکه اطلاع‌رسانی طلا و ارز است. ایران، {span_fa}.",
        )
    if chart_id == "iran_fx__gold_coin_emami_price_daily_2010_2026":
        return (
            "The daily market price of the Emami gold coin in rials, as the opening, high, "
            "low, and closing price. Figures are from the Tehran gold and currency exchange "
            f"(TGJU). Iran, {span}.",
            "قیمت روزانه سکه امامی به ریال، شامل قیمت آغاز، بیشترین، کمترین و پایانی. "
            f"ارقام از شبکه اطلاع‌رسانی طلا و ارز است. ایران، {span_fa}.",
        )
    return None


def prose_pair(chart_id, title, title_fa, source, year_range, countries, dirname):
    special = _special(chart_id, year_range)
    if special:
        return special
    title = strip_dates(title or "This series")
    title_fa = strip_dates(title_fa or title)
    variants, datasets, freq = _load(dirname)
    if source and source not in datasets:
        datasets.insert(0, source)
    iran_only = countries == ["IRN"]
    lead = _pick_primary(variants, title) if variants else None
    years, years_fa = _year_bits(year_range)
    where, where_fa = _where(countries)
    pubs_en, pubs_fa = _publishers(datasets)
    if lead is None:
        en = _publish_en(pubs_en, freq, years, where)
        fa = _publish_fa(pubs_fa, freq, years_fa, where_fa)
        return f"{title}. {en}", f"{title_fa}. {fa}"
    unit_en = _unit_word(lead["unit"], False, iran_only)
    unit_fa = _unit_word(lead["unit"], True, iran_only)
    labeled, bare_en, bare_fa = _others(variants, lead, title, iran_only)
    if _heterogeneous(variants):
        first_en = f"{title} brings together different measures. The series the page opens on is in {unit_en}." if unit_en else f"{title} brings together different measures."
        first_fa = f"{title_fa} چند سنجه متفاوت را کنار هم گذاشته است. سری آغاز صفحه به {unit_fa} است." if unit_fa else f"{title_fa} چند سنجه متفاوت را کنار هم گذاشته است."
        also_en = f"Other series on the page are in {_join(bare_en)}." if bare_en else ""
        also_fa = f"سری‌های دیگر به {_join(bare_fa, 'و')} هستند." if bare_fa else ""
    else:
        kind = _kind(title, lead)
        first_en = _opening_en(kind, title, unit_en, freq)
        first_fa = _opening_fa(kind, title_fa, unit_fa, freq)
        also_en = _also_en(labeled, bare_en)
        also_fa = _also_fa(labeled, bare_fa)
    second_en = _publish_en(pubs_en, freq, years, where)
    second_fa = _publish_fa(pubs_fa, freq, years_fa, where_fa)
    en = " ".join(part for part in (first_en, also_en, second_en) if part)
    fa = " ".join(part for part in (first_fa, also_fa, second_fa) if part)
    return en, fa
