"""Build the machine-readable discovery layer for the Iran Economic Database:

  catalog/CHARTS_INDEX.json  -- one JSON array, one object per chart_id in
                                 CHART_REGISTRY.csv, joined with data/charts/<id>/meta.json
                                 wherever that chart has already been materialized.
  catalog/CATEGORIES.json    -- the same chart_ids grouped by category, for a
                                 frontend nav/sidebar or an agent browsing by topic.

This is a pure read-and-join over two things that already exist:
  1. data/processed/CHART_REGISTRY.csv  -- the master flat index (never edited here).
  2. data/charts/<chart_id>/meta.json   -- per-chart metadata, materialized by a
     separate pipeline and still landing incrementally (as of writing, ~215 of
     ~1,790 registry rows have no data/charts/ folder yet -- an archival batch is
     being materialized concurrently). This script queries both FRESH every run and
     degrades gracefully for any registry row that isn't materialized yet: year_range/
     countries/row_count/data_path come back null and "materialized": false, rather
     than erroring or guessing.

Re-runnable: run this any time CHART_REGISTRY.csv grows or more data/charts/
folders land, and CHARTS_INDEX.json / CATEGORIES.json get fully regenerated
(not incrementally patched) from current disk state. Never writes anything
outside catalog/.

Chart-id -> folder-name note: a chart_id containing "/" (e.g. FAOSTAT item names
like "Swine / pigs") cannot be a literal folder name on disk, so the materializer
(scripts/analysis/build_layer3_charts.py) slugifies it via .replace("/", "_") for
the directory only; meta.json's own "chart_id" field, and this script's join, both
still use the original registry chart_id as the canonical identifier.

No fabricated metadata: every field below is either copied verbatim from
CHART_REGISTRY.csv / meta.json, or mechanically derived (see derive_description).
Nothing is guessed.

The registry column `notes` is internal. A curation note is never copied into
`description`. The public description says what is measured, the unit, the
source, and the coverage.
"""
import csv
import json
import os
import re
import sys

REGISTRY = "data/processed/CHART_REGISTRY.csv"
CHARTS_DIR = "data/charts"
OUT_INDEX = "catalog/CHARTS_INDEX.json"
OUT_CATEGORIES = "catalog/CATEGORIES.json"

_SENTENCE_RE = re.compile(r"^(.*?[.!?])(?:\s|$)")


def slugify(chart_id):
    """Mirror scripts/analysis/build_layer3_charts.py's slugify -- the only
    known filesystem-unsafe character actually used in a chart_id is '/'."""
    return chart_id.replace("/", "_")


# Phrases that mark a registry note rather than a public description.
_CURATION_RE = re.compile(
    r"quality audit|data-quality|split into|split from|commodity split|moved off|"
    r"kept as|rather than|clean match|variant-trim|project owner|explicitly requested|"
    r"flagship|wdi carries|wdi's|no wdi|corroborat|do not |registered as|placeholder|"
    r"bookkeeping|this project|project's|in this database|no independent curation|"
    r"not a numeric|worth a|companion|fundamentally different|hidden \(|this chart|"
    r"requested by|adds |no existing|already-registered|already registered|ambiguous|"
    r"flagged|combined into one|bundles |remaining smaller|too thin|standalone chart|"
    r"not a snapshot|genuinely continuous|longest of the|whole project|holdings|"
    r"real gap|honestly-disclosed|the only genuinely|different metric from|"
    r"other datasets already|row above|chart above|caveat:|judgment call|"
    r"reasonable match|not an exact name|same \d+-edition|cross-validation|"
    r"deliberately excluded|not covered by|future consolidation|likely duplicat|"
    r"chart-worthy|into one chart|do not replace|quality cull|unmerged|"
    r"which banks stayed|not registered|complements wdi|different measure|"
    r"different good|per-file convention|folder readme|__|daily observations|"
    r"extends back to|genuine difference|not a search failure|compilation",
    re.I,
)

_SOURCE_NAMES = {
    "wdi": "World Bank, World Development Indicators",
    "faostat": "FAOSTAT",
    "weo": "IMF, World Economic Outlook",
    "owid": "Our World in Data",
    "wid": "World Inequality Database",
    "tgju": "TGJU",
    "sci-iran-census": "Statistical Centre of Iran, population census",
    "cbi": "Central Bank of Iran",
    "imf": "International Monetary Fund",
}

_COUNTRY_NAMES = {
    "ARG": "Argentina", "ESP": "Spain", "IRN": "Iran", "IRQ": "Iraq",
    "ITA": "Italy", "KOR": "Korea", "RUS": "Russia", "SAU": "Saudi Arabia",
    "SUN": "the Soviet Union", "TUR": "Türkiye", "USA": "the United States",
    "VEN": "Venezuela",
}


def is_curation_note(text):
    return bool(text and _CURATION_RE.search(text))


def units_of(dirname):
    """Prefer the unit column. Where it is blank, the variant label carries it."""
    path = os.path.join(CHARTS_DIR, dirname, "data.csv")
    units, labels = [], []
    try:
        with open(path, newline="", encoding="utf-8", errors="replace") as f:
            for row in csv.DictReader(f):
                unit = (row.get("unit") or "").strip()
                label = (row.get("variant_label") or "").strip()
                if unit and unit not in units and len(units) < 4:
                    units.append(unit)
                elif not unit and label and label not in labels and len(labels) < 4:
                    labels.append(label)
                if len(units) >= 4:
                    break
    except FileNotFoundError:
        return []
    return units or labels


def place_phrase(countries):
    codes = [c for c in (countries or []) if c]
    if not codes:
        return ""
    if codes == ["IRN"]:
        return "Iran"
    if len(codes) > 12:
        return f"{len(codes)} countries"
    names = [_COUNTRY_NAMES.get(c, c) for c in codes]
    if len(names) == 1:
        return names[0]
    return ", ".join(names[:-1]) + ", and " + names[-1]


_UNIT_EN = {
    "ha": "hectares",
    "t": "tonnes",
    "kg/ha": "kilograms per hectare",
    "1000 t": "thousands of tonnes",
    "1000 no": "thousands of head",
    "rials per us$": "rials per US dollar",
    "rial per usd": "rials per US dollar",
    "irr per coin": "rials per coin",
    "rial per coin": "rials per coin",
    "percent": "percent",
    "%": "percent",
    "years": "years",
    "usd": "US dollars",
    "persons": "people",
    "aircraft": "aircraft",
    "destinations": "destinations",
    "count": "a count",
    "lcu": "local currency",
    "slc": "local currency",
    "twh": "terawatt-hours",
    "an": "animals",
    "rials": "rials",
    "billion rials": "billions of rials",
    "million rials": "millions of rials",
    "domestic currency": "local currency",
    "metric tons": "metric tons",
    "kcal/cap/d": "kilocalories per person per day",
    "kg/cap": "kilograms per person",
}
_UNIT_FA = {
    "ha": "هکتار",
    "t": "تن",
    "kg/ha": "کیلوگرم در هکتار",
    "1000 t": "هزار تن",
    "1000 no": "هزار رأس",
    "rials per us$": "ریال برای هر دلار",
    "rial per usd": "ریال برای هر دلار",
    "irr per coin": "ریال برای هر سکه",
    "rial per coin": "ریال برای هر سکه",
    "percent": "درصد",
    "%": "درصد",
    "years": "سال",
    "usd": "دلار",
    "persons": "نفر",
    "aircraft": "فروند",
    "destinations": "مقصد",
    "count": "شمارش",
    "lcu": "پول ملی",
    "slc": "پول ملی",
    "twh": "تراوات‌ساعت",
    "an": "رأس",
    "1000 an": "هزار رأس",
    "kg/an": "کیلوگرم برای هر رأس",
    "g/an": "گرم برای هر رأس",
    "kg/cap": "کیلوگرم برای هر نفر",
    "kcal/cap/d": "کیلوکالری برای هر نفر در روز",
    "no": "شمارش",
    "1000 no": "هزار عدد",
    "no/an": "تعداد برای هر رأس",
    "billion rials": "میلیارد ریال",
    "million rials": "میلیون ریال",
    "domestic currency": "پول ملی",
    "metric tons": "تن",
    "metric tons, gross weight": "تن، وزن ناخالص",
    "million usd": "میلیون دلار",
    "us dollar millions": "میلیون دلار",
    "rials": "ریال",
}
_COUNTRY_FA = {
    "ARG": "آرژانتین", "ESP": "اسپانیا", "IRN": "ایران", "IRQ": "عراق",
    "ITA": "ایتالیا", "KOR": "کره", "RUS": "روسیه", "SAU": "عربستان سعودی",
    "SUN": "اتحاد شوروی", "TUR": "ترکیه", "USA": "ایالات متحده", "VEN": "ونزوئلا",
}
_CODE_RE = re.compile(r"\b[A-Z]{1,6}(?:[._][A-Z0-9]{2,})+\b|__[A-Za-z0-9]")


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


def _year_span(year_range):
    if not isinstance(year_range, (list, tuple)) or len(year_range) < 2:
        return "", ""
    start, end = str(year_range[0] or ""), str(year_range[1] or "")
    if not start or not end:
        return "", ""
    if start == end:
        return start, start
    return start, end


def _place(countries, fa=False):
    codes = [c for c in (countries or []) if c]
    if not codes:
        return ""
    names_map = _COUNTRY_FA if fa else _COUNTRY_NAMES
    if codes == ["IRN"]:
        return "ایران" if fa else "Iran"
    names = [names_map.get(c, c) for c in codes]
    if len(names) > 12:
        n = len(names)
        return f"{n} کشور" if fa else f"{n} countries"
    return _join(names, "و" if fa else "and")


def _source_pair(source, chart_id):
    """Agency name in words. Indicator codes stay out of the sentence."""
    if chart_id == "fx__official_vs_parallel_gap_irn":
        return (
            "the World Bank and the International Monetary Fund for the official rate, "
            "Bahmani-Oskooee for the monthly free-market rate through 2010, and the "
            "Tehran gold and currency exchange (TGJU) for the daily free-market rate from 2011",
            "بانک جهانی و صندوق بین‌المللی پول برای نرخ رسمی، بهمنی اسکوئی برای نرخ ماهانه "
            "بازار آزاد تا ۲۰۱۰، و شبکه اطلاع‌رسانی طلا و ارز برای نرخ روزانه بازار آزاد از ۲۰۱۱",
        )
    low = (source or "").strip().lower()
    table = (
        ("faostat", "the Food and Agriculture Organization", "سازمان خواربار و کشاورزی ملل متحد"),
        ("imf-weo", "the International Monetary Fund, World Economic Outlook", "صندوق بین‌المللی پول، چشم‌انداز اقتصاد جهان"),
        ("weo", "the International Monetary Fund, World Economic Outlook", "صندوق بین‌المللی پول، چشم‌انداز اقتصاد جهان"),
        ("wid", "the World Inequality Database", "پایگاه نابرابری جهان"),
        ("owid", "Our World in Data", "دنیای ما در داده"),
        ("wdi", "the World Bank, World Development Indicators", "بانک جهانی، شاخص‌های توسعه جهان"),
        ("worldbank", "the World Bank", "بانک جهانی"),
        ("gfdd", "the World Bank Global Financial Development Database", "پایگاه توسعه مالی جهانی بانک جهانی"),
        ("tgju", "the Tehran gold and currency exchange (TGJU)", "شبکه اطلاع‌رسانی طلا و ارز"),
        ("pahlavi", "Pahlavi-era statistical publications", "آمارنامه‌های دوره پهلوی"),
        ("cia", "the US Central Intelligence Agency", "سازمان اطلاعات مرکزی آمریکا"),
        ("usgs", "the US Geological Survey", "سازمان زمین‌شناسی آمریکا"),
        ("frus", "the Foreign Relations of the United States series", "مجموعه روابط خارجی ایالات متحده"),
        ("sci-", "the Statistical Centre of Iran", "مرکز آمار ایران"),
        ("sci_", "the Statistical Centre of Iran", "مرکز آمار ایران"),
        ("cbi", "the Central Bank of Iran", "بانک مرکزی ایران"),
        ("bimeh", "Central Insurance of Iran", "بیمه مرکزی ایران"),
        ("unctad", "the UN Conference on Trade and Development", "کنفرانس تجارت و توسعه ملل متحد"),
        ("bcra", "the Central Bank of Argentina", "بانک مرکزی آرژانتین"),
        ("ine-portugal", "Statistics Portugal", "اداره آمار پرتغال"),
        ("iran-data-portal", "the Iran Data Portal", "درگاه داده‌های ایران"),
        ("opec", "OPEC", "اوپک"),
        ("ussr", "historical statistical yearbooks", "سالنامه‌های آماری تاریخی"),
        ("narodnoe", "historical statistical yearbooks", "سالنامه‌های آماری تاریخی"),
    )
    for key, en, fa in table:
        if low.startswith(key) or key in low.split(":")[0]:
            return en, fa
    # A long citation that already names an institution, with codes removed.
    cleaned = _CODE_RE.sub("", source or "")
    cleaned = re.sub(r"\([^)]*\)", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip(" ;,+.-")
    if cleaned and " " in cleaned and not re.search(r"[_/]", cleaned):
        return cleaned, cleaned
    return "the cited source", "منبع ذکرشده در بخش استنادها"


def _unit_words(units, title, fa=False):
    table = _UNIT_FA if fa else _UNIT_EN
    out = []
    title_l = (title or "").lower()
    for raw in units or []:
        text = (raw or "").strip()
        if not text or _CODE_RE.search(text):
            continue
        mapped = table.get(text.lower())
        if mapped:
            word = mapped
        elif re.fullmatch(r"[A-Za-z0-9%$/._-]{1,12}", text):
            continue
        else:
            word = text
        if fa and re.search(r"[A-Za-z]{4,}", word):
            continue
        if word.lower() in title_l or word in (title or ""):
            continue
        if word not in out:
            out.append(word)
        if len(out) >= 4:
            break
    return out


def _profile(dirname):
    labels, units = [], []
    freq = "annual"
    if not dirname:
        return labels, units, freq
    path = os.path.join(CHARTS_DIR, dirname, "data.csv")
    try:
        handle = open(path, newline="", encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return labels, units, freq
    with handle as f:
        for row in csv.DictReader(f):
            label = (row.get("variant_label") or "").strip()
            unit = (row.get("unit") or "").strip()
            if "computed" in f"{label} {unit}".lower():
                period = (row.get("original_period_label") or "").strip()
                if re.match(r"\d{4}[/-]\d{1,2}[/-]\d{1,2}$", period):
                    freq = "daily"
                elif freq == "annual" and re.match(r"\d{4}[/-]\d{1,2}$", period):
                    freq = "monthly"
                continue
            if label and label not in labels and len(labels) < 4 and not _CODE_RE.search(label):
                labels.append(label)
            if unit and unit not in units and len(units) < 5:
                units.append(unit)
            period = (row.get("original_period_label") or "").strip()
            if re.match(r"\d{4}[/-]\d{1,2}[/-]\d{1,2}$", period):
                freq = "daily"
            elif freq == "annual" and re.match(r"\d{4}[/-]\d{1,2}$", period):
                freq = "monthly"
    return labels, units, freq


def _special(chart_id, year_range):
    start, end = _year_span(year_range)
    span = f"{start} to {end}" if start and start != end else (start or "")
    span_fa = f"از {start} تا {end}" if start and start != end else (start or "")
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
    labels, units, freq = _profile(dirname)
    start, end = _year_span(year_range)
    years = f"{start} to {end}" if start and start != end else start
    years_fa = f"از {start} تا {end}" if start and start != end else start
    freq_en = {"daily": "Daily", "monthly": "Monthly", "annual": "Annual"}[freq]
    freq_fa = {"daily": "روزانه", "monthly": "ماهانه", "annual": "سالانه"}[freq]
    src_en, src_fa = _source_pair(source, chart_id)
    place = _place(countries, fa=False)
    place_fa = _place(countries, fa=True)
    unit_en = _unit_words(units, title, fa=False)
    unit_fa = _unit_words(units, title_fa or title, fa=True)
    title = strip_dates(title or "This series")
    title_fa = strip_dates(title_fa or title)
    def clean_label(label):
        label = re.sub(r"\s*\([^)]*\)", "", label)
        label = _CODE_RE.sub("", label)
        return re.sub(r"\s+", " ", label).strip(" ,")
    extra = []
    for label in labels:
        cleaned = clean_label(label)
        if not cleaned or cleaned.lower() in title.lower() or cleaned in extra:
            continue
        if re.search(r"[A-Za-z]{2,}[_-][A-Za-z0-9_]{3,}", cleaned):
            continue
        extra.append(cleaned)
    where = "Iran" if countries == ["IRN"] else "Iran and the comparison countries shown here"
    where_fa = "ایران" if countries == ["IRN"] else "ایران و کشورهای مقایسه‌ای همین نمودار"
    fa_names = {
        "Area harvested": "سطح برداشت", "Yield": "عملکرد", "Production": "تولید",
        "Import quantity": "مقدار واردات", "Export quantity": "مقدار صادرات",
    }
    extra_fa = [fa_names.get(item) for item in extra]
    extra_fa = [item for item in extra_fa if item]
    en = _prose_en(chart_id, title, unit_en[:3], extra, freq_en, years, src_en, where)
    fa = _prose_fa(chart_id, title_fa, unit_fa[:3], extra_fa, freq_fa, years_fa, src_fa, where_fa)
    return en, fa


def _prose_en(chart_id, title, units, extra, freq, years, source, where):
    n = sum(ord(c) for c in chart_id) % 3
    unit = _join(units)
    also = f", alongside {_join(extra)}" if extra else ""
    span = f" from {years}" if years else ""
    freq_l = freq.lower()
    if n == 0:
        first = f"{title} is recorded" + (f" in {unit}" if unit else "") + f"{also}."
        second = f"{source} publishes the {freq_l} figures{span} for {where}."
    elif n == 1:
        first = f"{source} reports {title}" + (f" in {unit}" if unit else "") + f"{also}."
        second = f"The observations are {freq_l}{span} and take in {where}."
    else:
        first = f"Read {title}" + (f" in {unit}" if unit else "") + f"{also}."
        second = f"These are {freq_l} figures{span}, issued by {source}, for {where}."
    return f"{first} {second}"


def _prose_fa(chart_id, title, units, extra, freq, years, source, where):
    n = sum(ord(c) for c in chart_id) % 3
    unit = _join(units, "و")
    also = f"، و در کنار آن {_join(extra, 'و')}" if extra else ""
    span = f"، {years}" if years else ""
    if n == 0:
        first = f"{title}" + (f" به {unit}" if unit else "") + f" ثبت شده است{also}."
        second = f"{source} این ارقام {freq} را{span} برای {where} منتشر می‌کند."
    elif n == 1:
        first = f"{source}، {title} را" + (f" به {unit}" if unit else "") + f" گزارش می‌کند{also}."
        second = f"مشاهده‌ها {freq} است{span} و {where} را در بر می‌گیرد."
    else:
        first = f"برای خواندن {title}، رقم‌ها" + (f" به {unit}" if unit else "") + f" آمده‌اند{also}."
        second = f"{source} آن‌ها را {freq} منتشر کرده است{span} و دامنه آن {where} است."
    return f"{first} {second}"


_DATE_IN_TITLE = re.compile(
    r"\s*[\(（]\s*\d{4}(?:[-/]\d{2}(?:[-/]\d{2})?)?\s*(?:to|–|—|تا)\s*\d{4}(?:[-/]\d{2}(?:[-/]\d{2})?)?\s*[\)）]\s*$"
)


def strip_dates(title):
    return _DATE_IN_TITLE.sub("", (title or "").strip()).strip().rstrip(".")


def agency_description(title, source, year_range, countries, units, chart_id="", title_fa="", dirname=""):
    en, _fa = prose_pair(chart_id, title, title_fa, source, year_range, countries, dirname)
    return en


def derive_description(title, notes, source=None, year_range=None, countries=None, units=None, chart_id="", title_fa="", dirname=""):
    """Public description. Registry notes are never copied onto the page."""
    del notes, units
    en, _fa = prose_pair(chart_id, title, title_fa, source, year_range, countries, dirname)
    return en


def parse_time_range(time_range_str):
    """CHART_REGISTRY.csv's time_range column is 'YYYY-YYYY' or a single 'YYYY'."""
    s = (time_range_str or "").strip()
    if not s:
        return None
    parts = s.split("-")
    if len(parts) == 2:
        return [parts[0].strip(), parts[1].strip()]
    return [s, s]


def load_registry():
    with open(REGISTRY, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def index_chart_dirs():
    """dir listing of data/charts/, queried fresh every run."""
    if not os.path.isdir(CHARTS_DIR):
        return set()
    return set(os.listdir(CHARTS_DIR))


def resolve_dir(chart_id, dirs):
    if chart_id in dirs:
        return chart_id
    alt = slugify(chart_id)
    if alt in dirs:
        return alt
    return None


def load_meta(dirname):
    path = os.path.join(CHARTS_DIR, dirname, "meta.json")
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def count_csv_rows(path):
    try:
        with open(path, newline="", encoding="utf-8", errors="replace") as f:
            return sum(1 for _ in csv.reader(f)) - 1  # minus header
    except FileNotFoundError:
        return None


def build_entry(row, dirs):
    chart_id = row["chart_id"]
    title = row["title"]
    category = row["category"] or None
    dirname = resolve_dir(chart_id, dirs)
    meta = load_meta(dirname) if dirname else None

    # citations: registry's citations_json is the canonical copy (present on
    # every row we've seen); fall back to meta.json's "citations" if a row
    # ever lacks it.
    citations = []
    raw_citations = (row.get("citations_json") or "").strip()
    if raw_citations:
        try:
            citations = json.loads(raw_citations)
        except json.JSONDecodeError:
            citations = []
    if not citations and meta and meta.get("citations"):
        citations = meta["citations"]

    if meta:
        year_range = meta.get("year_range")
        countries = meta.get("countries", [])
        data_path = os.path.join(CHARTS_DIR, dirname, "data.csv")
        row_count = meta.get("n_rows")
        if row_count is None:
            row_count = count_csv_rows(data_path)
        primary_source = row["primary_source"] or meta.get("sources") or None
        # registry category is the master taxonomy; only fall back to meta's
        # if the registry row is somehow blank.
        category = category or meta.get("category")
    else:
        year_range = parse_time_range(row.get("time_range"))
        countries = []
        data_path = None
        row_count = None
        primary_source = row["primary_source"] or None

    description, description_fa = prose_pair(
        chart_id, title, row.get("title_fa") or "", primary_source,
        year_range, countries, dirname or "",
    )

    return {
        "chart_id": chart_id,
        "title": title,
        "title_fa": row.get("title_fa") or None,
        "category": category,
        "category_fa": row.get("category_fa") or None,
        "description": description,
        "description_fa": description_fa,
        "year_range": year_range,
        "countries": countries,
        "primary_source": primary_source,
        "citations": citations,
        "data_path": data_path,
        "row_count": row_count,
        "status": row.get("status") or None,
        "merged_into": row.get("merged_into") or None,
        "materialized": meta is not None,
    }


def patch_descriptions():
    """Plain-language descriptions for every live page, in English and Persian."""
    with open(OUT_INDEX, encoding="utf-8") as f:
        entries = json.load(f)
    dirs = index_chart_dirs()
    titles = {
        "fx__official_vs_parallel_gap_irn": (
            "US Dollar Exchange Rate (Free Market and Official)",
            "نرخ دلار آمریکا (بازار آزاد و رسمی)",
        ),
        "wdi__NY.GDP.MKTP": (
            "Gross Domestic Product",
            "تولید ناخالص داخلی",
        ),
    }
    changed = 0
    for entry in entries:
        if not entry.get("materialized"):
            continue
        if entry.get("status") == "merged" and entry.get("merged_into"):
            continue
        cid = entry["chart_id"]
        if cid in titles:
            entry["title"], entry["title_fa"] = titles[cid]
        else:
            entry["title"] = strip_dates(entry.get("title") or "")
            entry["title_fa"] = strip_dates(entry.get("title_fa") or "")
        dirname = resolve_dir(cid, dirs) or ""
        en, fa = prose_pair(
            cid, entry.get("title"), entry.get("title_fa") or "",
            entry.get("primary_source"), entry.get("year_range"),
            entry.get("countries"), dirname,
        )
        entry["description"] = en
        entry["description_fa"] = fa
        changed += 1
    with open(OUT_INDEX, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)
    print(f"rewrote {changed} descriptions")


def main():
    if "--patch-descriptions" in sys.argv:
        patch_descriptions()
        return
    registry_rows = load_registry()
    dirs = index_chart_dirs()

    entries = [build_entry(row, dirs) for row in registry_rows]
    entries.sort(key=lambda e: e["chart_id"])

    os.makedirs("catalog", exist_ok=True)
    with open(OUT_INDEX, "w", encoding="utf-8") as f:
        json.dump(entries, f, indent=2, ensure_ascii=False)

    categories = {}
    for e in entries:
        cat = e["category"] or "Uncategorized"
        categories.setdefault(cat, []).append(e["chart_id"])
    for cat in categories:
        categories[cat].sort()
    categories_out = {cat: categories[cat] for cat in sorted(categories)}
    with open(OUT_CATEGORIES, "w", encoding="utf-8") as f:
        json.dump(categories_out, f, indent=2, ensure_ascii=False)

    materialized_n = sum(1 for e in entries if e["materialized"])
    print(f"CHART_REGISTRY.csv rows: {len(registry_rows)}")
    print(f"materialized (data/charts/ folder found): {materialized_n}")
    print(f"not yet materialized: {len(entries) - materialized_n}")
    print(f"categories: {len(categories_out)}")
    print(f"wrote {OUT_INDEX}")
    print(f"wrote {OUT_CATEGORIES}")


if __name__ == "__main__":
    main()
