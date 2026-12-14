#!/usr/bin/env python3
"""Audit every chart the site can serve.

Mirrors the read path in web/src/lib/data/catalog.ts, web/src/lib/data/payload.ts,
web/src/lib/charts/variant-labels.ts, and the default view in
web/src/app/[locale]/charts/[chartId]/page.tsx.

Writes:
  /tmp/chart-audit/to-render.jsonl
  /tmp/chart-audit/analysis.json
  AUDIT-charts.md                         (when render results are present)
  audit/sitemap-urls-before.txt

Usage:
  python3 scripts/audit/build_chart_audit.py analyze
  node scripts/audit/render_charts.mjs /tmp/chart-audit/to-render.jsonl /tmp/chart-audit/render.jsonl
  python3 scripts/audit/build_chart_audit.py assemble
"""
from __future__ import annotations

import csv
import json
import os
import re
import sys
from collections import Counter, defaultdict
from urllib.parse import quote

csv.field_size_limit(10**9)

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = "/tmp/chart-audit"
BASE = "https://iranindata.org"

# Display rules copied from web/src/lib/charts/variant-labels.ts. The audit
# reports the string the dropdown actually shows.
RULES = [
    (re.compile(r"^Producer Price Index", re.I), "Producer price index (2014 to 2016 average = 100)", False),
    (re.compile(r"Producer Price \(LCU/tonne\).*archive", re.I), "Producer price, local currency per tonne (FAO pre-1991 archive)", False),
    (re.compile(r"Producer Price \(LCU/tonne\)", re.I), "Producer price, local currency per tonne", False),
    (re.compile(r"Producer Price \(SLC/tonne\)", re.I), "Producer price, standardised local currency per tonne", False),
    (re.compile(r"Producer Price \(USD/tonne\)", re.I), "Producer price, US dollars per tonne", False),
    (re.compile(r"Food supply \(kcal/capita/day\).*historic", re.I), "Food supply, calories per person per day (FAO historic series)", False),
    (re.compile(r"Food supply \(kcal/capita/day\)", re.I), "Food supply, calories per person per day", False),
    (re.compile(r"Food supply quantity \(kg/capita/yr\).*historic", re.I), "Food supply, kg per person per year (FAO historic series)", False),
    (re.compile(r"Food supply quantity \(kg/capita/yr\)", re.I), "Food supply, kg per person per year", False),
    (re.compile(r"Domestic supply quantity.*historic", re.I), "Domestic supply (FAO historic series)", False),
    (re.compile(r"Domestic supply quantity", re.I), "Domestic supply", False),
    (re.compile(r"^Producing Animals/Slaughtered", re.I), "Animals slaughtered", False),
    (re.compile(r"^Yield/Carcass Weight", re.I), "Carcass weight per animal", False),
    (re.compile(r"^Area harvested", re.I), "Area harvested", False),
    (re.compile(r"^Export quantity", re.I), "Exports", False),
    (re.compile(r"^Import quantity", re.I), "Imports", False),
    (re.compile(r"^Milk Animals", re.I), "Milk animals", False),
    (re.compile(r"^Stocks$", re.I), "Livestock stocks", False),
    (re.compile(r"^Yield$", re.I), "Yield", False),
    (re.compile(r"^Production$", re.I), "Production", False),
    (re.compile(r"constant\s+(\d{4}\s+)?(international\s+)?US?\$|constant.*U\.?S\.? dollars", re.I), "US dollars, adjusted for inflation", True),
    (re.compile(r"current\s+(international\s+)?US?\$|current.*U\.?S\.? dollars", re.I), "US dollars, not adjusted for inflation", False),
    (re.compile(r"constant\s+LCU", re.I), "Rial, adjusted for Iran's inflation", True),
    (re.compile(r"current\s+LCU", re.I), "Rial, not adjusted for inflation", False),
]


def enc(s: str) -> str:
    # encodeURIComponent: leave unreserved plus ! ~ * ' ( )
    return quote(s, safe="-_.!~*'()")


def display_label(raw: str, labels_map: dict) -> str:
    for pat, text, append_year in RULES:
        if pat.search(raw or ""):
            suffix = ""
            if append_year:
                m = re.search(r"constant\s+(\d{4})", raw or "", re.I)
                if m:
                    suffix = f" ({m.group(1)} prices)"
            return text + suffix
    mapped = labels_map.get((raw or "").strip()) or {}
    if mapped.get("en"):
        return mapped["en"]
    return re.sub(r"\s*[—–]\s*", ", ", raw or "")


def fnum(s):
    if s is None:
        return None
    s = str(s).strip()
    if s == "" or s.lower() in ("na", "nan", "null", "none"):
        return None
    try:
        v = float(s)
    except ValueError:
        return None
    if v != v or v in (float("inf"), float("-inf")):
        return None
    return v


def parse_period(label: str, row_year: int):
    s = (label or "").strip()
    m = re.match(r"^(\d{4})[/\-.](\d{1,2})(?:[/\-.](\d{1,2}))?$", s)
    if m:
        y, mo = int(m.group(1)), int(m.group(2))
        d = int(m.group(3)) if m.group(3) else 15
    else:
        m = re.match(r"^(\d{4})M(\d{1,2})$", s, re.I)
        if m:
            y, mo, d = int(m.group(1)), int(m.group(2)), 15
        else:
            m = re.match(r"^(\d{4})Q([1-4])$", s, re.I)
            if not m:
                return None
            y = int(m.group(1))
            mo = (int(m.group(2)) - 1) * 3 + 2
            d = 15
    if not (1 <= mo <= 12 and 1 <= d <= 31):
        return None
    if abs(y - row_year) > 1:
        return None
    # noon UTC, matching payload.ts
    import calendar
    try:
        import datetime
        return int(datetime.datetime(y, mo, d, 12, tzinfo=datetime.timezone.utc).timestamp() * 1000)
    except ValueError:
        return None


def folder(chart_id: str) -> str:
    return chart_id.replace("/", "_")


def concept(code: str, label: str, unit: str) -> str:
    blob = f"{code} {label} {unit}".lower()
    if any(x in blob for x in ["%", "percent", "درصد"]) or code.upper().endswith(".ZG") or code.upper().endswith(".ZS"):
        # .ZS is a share. A code can also be a level with a parenthetical percent
        # only in the label. Prefer the code suffix when it is unambiguous.
        if code.upper().endswith((".CD", ".KD", ".CN", ".KN")) and ".ZS" not in code.upper() and ".ZG" not in code.upper():
            pass
        else:
            if "%" in blob or "percent" in blob or "درصد" in blob or code.upper().endswith((".ZG", ".ZS")):
                return "percent"
    c = code.upper()
    lab = label.lower()
    un = unit.lower()
    if "slc" in un or "slc" in lab:
        return "money"
    if "index" in lab or "index" in un or "= 100" in lab or "=100" in lab or "pmi" in lab:
        if not any(x in lab for x in ["current us$", "constant"]):
            return "index"
    money_real = (
        "COMPUTED_REAL" in c
        or c.endswith("USD_REAL_2015")
        or c.endswith(".KD")
        or "constant" in lab and ("us$" in lab or "usd" in lab or "dollar" in lab)
        or "constant" in lab and "lcu" in lab
        or c.endswith(".KN")
    )
    money_nom = (
        c.endswith(".CD")
        or c.endswith("USD_NOMINAL")
        or "current us$" in lab
        or "current lcu" in lab
        or c.endswith(".CN")
        or any(x in un for x in ["rial", "toman", "usd", "us$", "lcu", "irr"])
        or any(x in lab for x in ["rial", "toman", " us$", "usd", "lcu"])
    )
    if money_real or money_nom:
        return "money"
    # physical unit from the unit column, else the label
    u = unit.strip() or label
    ul = u.lower()
    if "kcal" in ul:
        return "kcal"
    if "kg/ha" in ul or "kg per ha" in ul:
        return "kg/ha"
    if re.search(r"\bha\b|hectare", ul):
        return "ha"
    if re.search(r"\bkg\b|kilogram", ul):
        return "kg"
    if re.search(r"\b(t|tonne|tonnes|1000 t)\b", ul):
        return "tonnes"
    if "barrel" in ul or "bbl" in ul:
        return "barrels"
    if "person" in ul or "people" in ul or "head" in ul:
        return "people"
    if u.strip():
        return "unit:" + u.strip()[:40]
    return "unspecified"


def money_side(code: str, label: str, unit: str) -> str | None:
    """nominal_usd, real_usd, nominal_lcu, real_lcu, or None."""
    c = code.upper()
    lab = (label or "").lower()
    un = (unit or "").lower()
    blob = f"{lab} {un}"
    if any(x in blob for x in ["%", "percent"]) or c.endswith(".ZG") or c.endswith(".ZS"):
        return None
    if "index" in blob and "us$" not in blob and "lcu" not in blob and "rial" not in blob:
        return None
    usd = any(x in blob for x in ["us$", "usd", "u.s. dollar", "us dollar"]) or c.endswith(".CD") or c.endswith(".KD") or "USD" in c
    lcu = (
        any(x in blob for x in ["lcu", "rial", "toman", "irr", "ریال", "slc"])
        or c.endswith(".CN")
        or c.endswith(".KN")
    )
    real = (
        "constant" in lab
        or "real" in lab
        or "COMPUTED_REAL" in c
        or c.endswith(".KD")
        or c.endswith(".KN")
        or c.endswith("USD_REAL_2015")
    )
    # .KD.ZG is a growth rate, already returned None via .ZG
    if usd and not lcu:
        return "real_usd" if real else "nominal_usd"
    if lcu and not usd:
        return "real_lcu" if real else "nominal_lcu"
    if usd and lcu:
        return "real_usd" if real else "nominal_usd"
    return None


def pearson(pairs):
    n = len(pairs)
    if n < 6:
        return None
    xs = [a for a, _ in pairs]
    ys = [b for _, b in pairs]
    mx = sum(xs) / n
    my = sum(ys) / n
    num = sum((a - mx) * (b - my) for a, b in pairs)
    dx = sum((a - mx) ** 2 for a in xs) ** 0.5
    dy = sum((b - my) ** 2 for b in ys) ** 0.5
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def closed_window(chart_id: str, title: str) -> bool:
    if re.search(r"(19|20)\d{2}", chart_id) and re.search(r"_\d{2,4}$", chart_id):
        return True
    if re.search(r"13\d{2}", chart_id):
        return True
    if re.search(r"\b(18|19|20)\d{2}\b", title) and re.search(r"\b(to|–|-)\b", title):
        return True
    return False


def is_slice(chart_id: str, title: str) -> bool:
    blob = f"{chart_id} {title}".lower()
    keys = [
        "province", "by_sector", "by sector", "age_group", "age group",
        "coicop", "creditor", "un_agencies", "by_company", "by company",
        "by_agency", "sex_ratio", "household_size",
        "religion", "by_region", "region", "by_class", "household",
    ]
    return any(k in blob for k in keys)


def is_commodity_bundle(chart_id: str, title: str, labels: list[str]) -> bool:
    blob = f"{chart_id} {title}".lower()
    if is_slice(chart_id, title):
        return False
    if "by_commodity" in blob or "by commodity" in blob:
        return True
    prefixes = []
    suffixes = []
    for lab in labels:
        if "," not in lab:
            return False
        a, b = lab.split(",", 1)
        prefixes.append(a.strip().lower())
        suffixes.append(b.strip().lower())
    if len(labels) < 4 or len(set(suffixes)) != 1 or len(set(prefixes)) < 4:
        return False
    suffix = suffixes[0]
    if suffix not in ("import value", "export value"):
        return False
    return True


def load_catalog():
    with open(os.path.join(ROOT, "catalog/CHARTS_INDEX.json"), encoding="utf-8") as f:
        return json.load(f)


def load_registry():
    reg = {}
    with open(os.path.join(ROOT, "data/processed/CHART_REGISTRY.csv"), newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            reg[r["chart_id"]] = r
    return reg


def load_labels():
    path = os.path.join(ROOT, "web/src/lib/charts/variant-labels-map.json")
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("labels") or {}


def read_chart(chart_id: str):
    path = os.path.join(ROOT, "data/charts", folder(chart_id), "data.csv")
    if not os.path.exists(path):
        return None
    variants = {}  # code -> dict
    order = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            year = fnum(row.get("year"))
            value = fnum(row.get("value"))
            if year is None or value is None:
                continue
            year = int(year)
            code = row.get("variant_code") or ""
            if code not in variants:
                variants[code] = {
                    "code": code,
                    "label": row.get("variant_label") or "",
                    "unit": row.get("unit") or "",
                    "source": row.get("source_dataset") or "",
                    "annual": {},  # (iso, year) -> value, last wins
                    "iran_annual": {},
                    "periods": [],  # (ms, iso, value, label) only kept if we see subyear; filled in second pass? keep all period ms for iran of this code
                    "n": 0,
                    "iran_n": 0,
                    "countries": set(),
                    "ymin": year,
                    "ymax": year,
                    "last_label": "",
                    "last_sort": "",
                }
                order.append(code)
            v = variants[code]
            iso = row.get("country_iso3") or ""
            v["n"] += 1
            v["countries"].add(iso)
            v["annual"][(iso, year)] = value
            if iso == "IRN":
                v["iran_n"] += 1
                v["iran_annual"][year] = value
            if year < v["ymin"]:
                v["ymin"] = year
            if year > v["ymax"]:
                v["ymax"] = year
            pl = (row.get("original_period_label") or "").strip()
            sortk = pl or f"{year:04d}"
            if sortk >= v["last_sort"]:
                v["last_sort"] = sortk
                v["last_label"] = pl or str(year)
            if pl and iso == "IRN":
                ms = parse_period(pl, year)
                if ms is not None:
                    v["periods"].append((ms, value, pl))
    return {"order": order, "variants": variants, "path": path}


def freq_of(variant) -> str:
    labels = [p[2] for p in variant["periods"]]
    if len(labels) >= 24:
        if sum(1 for s in labels if re.search(r"\d[/\-.]\d{1,2}[/\-.]\d", s)) >= 24:
            return "daily"
        if sum(1 for s in labels if re.search(r"Q[1-4]", s, re.I)) >= 8:
            return "quarterly"
        return "monthly"
    return "annual"


def time_mode(variant) -> bool:
    pts = variant["periods"]
    if len(pts) < 24:
        return False
    times = {ms for ms, _, _ in pts}
    ys = set()
    for _, _, lab in pts:
        m = re.match(r"^(\d{4})", lab)
        if m:
            ys.add(int(m.group(1)))
    if not ys:
        return False
    return len(times) >= len(ys) * 2


def pick_default(order, variants):
    for code in order:
        blob = f"{code} {variants[code]['label']}"
        if re.search(r"parallel|black[\s_-]?market|بازار\s*آزاد", blob, re.I):
            return code
    return order[0] if order else ""


def analyze():
    os.makedirs(TMP, exist_ok=True)
    catalog = load_catalog()
    registry = load_registry()
    labels_map = load_labels()
    live = [e for e in catalog if e.get("materialized") and e.get("status") != "merged"]
    live.sort(key=lambda e: e["chart_id"])

    charts = []
    render_jobs = []
    title_index = defaultdict(list)

    for e in live:
        title_index[e.get("title") or ""].append(e["chart_id"])

    for e in live:
        cid = e["chart_id"]
        parsed = read_chart(cid)
        meta_path = os.path.join(ROOT, "data/charts", folder(cid), "meta.json")
        meta = {}
        if os.path.exists(meta_path):
            with open(meta_path, encoding="utf-8") as f:
                meta = json.load(f)
        problems = []
        series = []
        if parsed is None:
            charts.append({
                "chart_id": cid,
                "title": e.get("title"),
                "missing_csv": True,
                "problems": ["MISSING_CSV"],
            })
            continue
        variants = parsed["variants"]
        order = parsed["order"]
        if not order:
            raw_n = 0
            with open(parsed["path"], encoding="utf-8") as f:
                raw_n = max(0, sum(1 for _ in f) - 1)
            charts.append({
                "chart_id": cid,
                "title": e.get("title"),
                "title_fa": e.get("title_fa"),
                "category": e.get("category"),
                "source": e.get("primary_source"),
                "description": e.get("description") or "",
                "countries": [],
                "year_range_meta": e.get("year_range"),
                "data_years": [None, None],
                "n_rows_meta": None,
                "default": "",
                "series": [],
                "problems": [{
                    "code": "ROWS_DROPPED",
                    "detail": f"The CSV has {raw_n} data rows and the page plots none. "
                    "getChartData in catalog.ts drops a row whose year is not a finite number. "
                    "On this file the year column is empty. The period labels are crop years such as 2010/11, "
                    "so they never reach buildChartPayload. Fix: set year from the start of the crop year and keep the period label. Do not delete the file.",
                }],
                "last": "",
                "prefix": cid.split("__")[0] if "__" in cid else cid,
                "closed": True,
                "csv": f"data/charts/{folder(cid)}/data.csv",
                "meta": f"data/charts/{folder(cid)}/meta.json",
            })
            continue
        countries = sorted({iso for v in variants.values() for iso in v["countries"]})
        has_iran = "IRN" in countries
        default = pick_default(order, variants)

        concepts = []
        sides = set()
        for code in order:
            v = variants[code]
            disp = display_label(v["label"], labels_map)
            side = money_side(code, v["label"], v["unit"])
            if side:
                sides.add(side)
            conc = concept(code, v["label"], v["unit"])
            concepts.append(conc)
            freq = freq_of(v)
            series.append({
                "code": code,
                "label": v["label"],
                "display": disp,
                "unit": v["unit"],
                "source": v["source"],
                "freq": freq,
                "iran_n": v["iran_n"],
                "n": v["n"],
                "ymin": v["ymin"],
                "ymax": v["ymax"],
                "last": v["last_label"],
                "concept": conc,
                "side": side,
                "time": time_mode(v),
            })

        # distinct measures, ignoring the money-toggle collapse
        concept_set = set(concepts)
        non_money = {c for c in concept_set if c != "money"}
        if len(non_money) >= 2 or (non_money and "money" in concept_set):
            # a percent next to a money level, or ha next to tonnes
            if not is_slice(cid, e.get("title") or ""):
                problems.append({
                    "code": "DISTINCT_SERIES",
                    "detail": "Variants are different measures (different units), shown as one dropdown: "
                    + ", ".join(f"{s['code']} [{s['concept']}]" for s in series),
                })

        labels = [variants[c]["label"] for c in order]
        if is_commodity_bundle(cid, e.get("title") or "", labels):
            problems.append({
                "code": "COMMODITY_BUNDLE",
                "detail": "Different commodities are variants of one page: "
                + "; ".join(labels[:8])
                + (" ..." if len(labels) > 8 else ""),
            })

        if is_slice(cid, e.get("title") or "") and len(order) >= 8:
            problems.append({
                "code": "SLICE_DROPDOWN",
                "detail": f"{len(order)} slices (province, sector, age, or agency) are variants. "
                "The page draws one slice at a time. Splitting them is ambiguous.",
            })

        # near duplicates on Iran annual overlap
        codes = [c for c in order if len(variants[c]["iran_annual"]) >= 6]
        for i, a in enumerate(codes):
            for b in codes[i + 1:]:
                years = sorted(set(variants[a]["iran_annual"]) & set(variants[b]["iran_annual"]))
                pairs = [(variants[a]["iran_annual"][y], variants[b]["iran_annual"][y]) for y in years]
                pairs = [(x, y) for x, y in pairs if y not in (0, None)]
                r = pearson(pairs)
                if r is None or r < 0.995:
                    continue
                ratios = sorted(x / y for x, y in pairs if y)
                if not ratios:
                    continue
                med = ratios[len(ratios) // 2]
                if 0.98 <= med <= 1.02:
                    problems.append({
                        "code": "NEAR_DUPLICATE",
                        "detail": f"{a} and {b} match on Iran for {len(pairs)} overlapping years "
                        f"(correlation {r:.3f}, median ratio {med:.3f}). Both stay. They should be labelled as the same measure.",
                    })

        # money gaps
        if "nominal_usd" in sides and "real_usd" not in sides:
            nom = [s["code"] for s in series if s["side"] == "nominal_usd"]
            problems.append({
                "code": "NO_REAL_USD",
                "detail": "Nominal USD series with no real series beside them: " + ", ".join(nom),
            })
        if "nominal_lcu" in sides and "real_lcu" not in sides:
            nom = [s["code"] for s in series if s["side"] == "nominal_lcu"]
            problems.append({
                "code": "NO_REAL_LCU",
                "detail": "Nominal rial, toman, or local-currency series with no inflation-adjusted series beside them: " + ", ".join(nom),
            })
        if "real_usd" in sides:
            real_codes = [s for s in series if s["side"] == "real_usd"]
            # The dropdown text for WDI constant dollars does not name the deflator.
            misleading = [s for s in real_codes if s["display"].startswith("US dollars, adjusted for inflation")]
            if misleading or any("COMPUTED_REAL" in s["code"] or s["code"].upper().endswith(".KD") for s in real_codes):
                problems.append({
                    "code": "REAL_USD_DEFLATOR_UNNAMED",
                    "detail": "Real USD series "
                    + ", ".join(s["code"] for s in real_codes)
                    + ". The dropdown says \"US dollars, adjusted for inflation\" when the rewrite rule matches, "
                    "and it does not say whether that is BLS CPI-U or the World Bank constant-dollar method "
                    "(local prices, then the 2015 exchange rate). Those are different series. "
                    "Display: " + " | ".join(s["display"] for s in real_codes[:3]),
                })

        if any(s["display"].startswith("Rial,") for s in series) and any(c != "IRN" for c in countries):
            problems.append({
                "code": "LCU_LABELLED_RIAL",
                "detail": "The dropdown calls local currency \"Rial\" (variant-labels.ts). "
                "Comparators on this page are " + ", ".join(c for c in countries if c != "IRN")
                + ". Their local currency is not the rial. The Iran line is the rial.",
            })

        # wrong default
        if default:
            dlab = (variants[default]["label"] + " " + default).lower()
            if re.search(r"change_pct|change_abs|(?:^|[_\s,])(open|low|high)$", dlab):
                close = next((c for c in order if re.search(r"close|last", c, re.I)), None)
                level = next((c for c in order if not re.search(r"change_", c, re.I)), None)
                problems.append({
                    "code": "WRONG_DEFAULT",
                    "detail": f"pickDefaultVariant returns `{default}` because it is the first label matching \"parallel\", "
                    f"or the first variant. A level series exists: `{close or level}`.",
                })
            title_l = (e.get("title") or "").lower()
            if "production" in title_l and variants[default]["label"].lower().startswith("area harvested"):
                prod = next((c for c in order if variants[c]["label"].lower().startswith("production")), None)
                if prod:
                    problems.append({
                        "code": "WRONG_DEFAULT",
                        "detail": f"The page is titled as production but the first variant drawn is `{default}` (area harvested). Production is `{prod}`.",
                    })

        # missing unit on the displayed string
        for s in series:
            disp = s["display"].lower()
            has_unit_word = bool(re.search(
                r"%|pct\b|dollar|rial|toman|tonne|kg|hectare|index|kcal|barrel|person|ha\b|usd|lcu|irr|local currency|per |million|thousand|count|ratio|share|years|rank|number of",
                disp,
            ))
            if not s["unit"].strip() and not has_unit_word:
                problems.append({
                    "code": "MISSING_UNIT",
                    "detail": f"`{s['code']}` has an empty unit column and the dropdown text \"{s['display']}\" does not state a unit.",
                })
                break

        # daily noise
        if default and time_mode(variants[default]) and len(variants[default]["periods"]) >= 250:
            problems.append({
                "code": "DAILY_NOISE",
                "detail": f"Default series `{default}` is plotted daily ({len(variants[default]['periods'])} points) "
                "with no monthly aggregate. line-option.ts uses lttb sampling, not a monthly mean.",
            })

        # axis
        if default:
            vals = list(variants[default]["iran_annual"].values()) or [
                v for (_iso, _y), v in variants[default]["annual"].items()
            ]
            if vals:
                vmin, vmax = min(vals), max(vals)
                if vmin >= 0 and vmax > 0 and vmin / vmax >= 0.5 and concept(default, variants[default]["label"], variants[default]["unit"]) == "index":
                    problems.append({
                        "code": "AXIS_FLATTENS_INDEX",
                        "detail": f"Default series min {vmin:.4g}, max {vmax:.4g}. "
                        "line-option.ts sets yMin to 0 for every non-negative series, so an index that stays in a band is drawn against zero.",
                    })

        # year range
        data_years = []
        for v in variants.values():
            data_years.append(v["ymin"])
            data_years.append(v["ymax"])
        if data_years:
            d0, d1 = min(data_years), max(data_years)
        else:
            d0 = d1 = None
        meta_range = meta.get("year_range") or e.get("year_range")
        if d0 is not None and isinstance(meta_range, list) and len(meta_range) >= 2:
            try:
                m0, m1 = int(str(meta_range[0])[:4]), int(str(meta_range[1])[:4])
                if m0 != d0 or m1 != d1:
                    problems.append({
                        "code": "YEAR_RANGE_MISMATCH",
                        "detail": f"meta.json year_range is {meta_range[0]}-{meta_range[1]} but the CSV runs {d0}-{d1}.",
                    })
            except ValueError:
                pass

        # thin iran
        iran_points = sum(v["iran_n"] for v in variants.values())
        if has_iran and iran_points == 0:
            problems.append({
                "code": "NO_IRAN_POINTS",
                "detail": "Iran is listed but every Iran value was non-numeric or absent. Do not delete the file.",
            })
        elif has_iran:
            best = max((v["iran_n"] for v in variants.values()), default=0)
            if best < 4 and not closed_window(cid, e.get("title") or ""):
                problems.append({
                    "code": "THIN",
                    "detail": f"The fullest Iran series has {best} points. This may be all the source published. Do not delete it.",
                })

        # A World Bank indicator code sitting on a non-WDI chart is a series from another dataset.
        if not cid.startswith("wdi__") and not cid.startswith("proposed__"):
            grafted = [
                s["code"] for s in series
                if re.match(r"^[A-Z]{2}\.[A-Z0-9_.]+$", s["code"])
            ]
            if grafted:
                problems.append({
                    "code": "GRAFTED_SERIES",
                    "detail": "These variant codes are World Bank indicator ids on a chart that is not a WDI page: "
                    + ", ".join(grafted)
                    + ". They widen the year range and they are a different measure from the chart title.",
                })

        # Title names a Solar Hijri window the CSV does not match, usually because another series was appended.
        sh = re.search(r"SH\s*(13\d{2})\s*[-–]\s*(13\d{2})", e.get("title") or "")
        if sh and d0 is not None:
            g0, g1 = int(sh.group(1)) + 621, int(sh.group(2)) + 621
            if d0 < g0 - 3 or d1 > g1 + 3:
                problems.append({
                    "code": "TITLE_WINDOW",
                    "detail": f"The title says SH{sh.group(1)}-{sh.group(2)} (about {g0}-{g1}) but the CSV runs {d0}-{d1}.",
                })

        # last date for staleness, filled after the loop
        lasts = [s["last"] for s in series]
        last = max(lasts) if lasts else ""

        # render job: same countries as the page's SSR
        if default:
            v = variants[default]
            if time_mode(v):
                pts = sorted((ms, val) for ms, val, _lab in v["periods"])
                # Iran only in periods already
                job_series = [{"name": "Iran", "points": [[ms, val] for ms, val in pts]}]
                zero = bool(pts) and min(val for _, val in pts) >= 0
                render_jobs.append({"id": cid, "time": True, "zero": zero, "series": job_series})
            else:
                isos = ["IRN"] if has_iran else countries
                job_series = []
                allv = []
                for iso in isos:
                    pts = sorted((y, val) for (i, y), val in v["annual"].items() if i == iso)
                    if not pts:
                        continue
                    job_series.append({"name": iso, "points": [[y, val] for y, val in pts]})
                    allv.extend(val for _, val in pts)
                zero = bool(allv) and min(allv) >= 0
                render_jobs.append({"id": cid, "time": False, "zero": zero, "series": job_series})

        charts.append({
            "chart_id": cid,
            "title": e.get("title"),
            "title_fa": e.get("title_fa"),
            "category": e.get("category"),
            "source": e.get("primary_source"),
            "description": e.get("description") or "",
            "countries": countries,
            "year_range_meta": meta_range,
            "data_years": [d0, d1],
            "n_rows_meta": meta.get("n_rows"),
            "default": default,
            "series": series,
            "problems": problems,
            "last": last,
            "prefix": cid.split("__")[0] if "__" in cid else cid,
            "closed": closed_window(cid, e.get("title") or ""),
            "csv": f"data/charts/{folder(cid)}/data.csv",
            "meta": f"data/charts/{folder(cid)}/meta.json",
        })

    # shared titles
    for ch in charts:
        ids = title_index.get(ch.get("title") or "", [])
        if ch.get("title") and len(ids) > 1:
            others = [i for i in ids if i != ch["chart_id"]]
            ch["problems"].append({
                "code": "SHARED_TITLE",
                "detail": "The same English title is used by " + ", ".join(others[:6])
                + (f" and {len(others) - 6} more" if len(others) > 6 else "")
                + ". Keep every page. Disambiguate the title with the measure.",
            })

    # staleness vs peers in the same source prefix
    by_prefix = defaultdict(list)
    for ch in charts:
        if ch.get("missing_csv"):
            continue
        # last year
        try:
            y = int(re.match(r"^(\d{4})", ch["last"] or "").group(1))
        except (AttributeError, ValueError):
            y = ch["data_years"][1] if ch.get("data_years") else None
        ch["last_year"] = y
        if y and not ch["closed"]:
            by_prefix[ch["prefix"]].append(y)
    for ch in charts:
        ys = by_prefix.get(ch.get("prefix") or "", [])
        if not ys or ch.get("closed") or not ch.get("last_year"):
            continue
        ys_sorted = sorted(ys)
        p90 = ys_sorted[int(0.9 * (len(ys_sorted) - 1))]
        if p90 - ch["last_year"] >= 4 and ch["last_year"] < 2022:
            historic_fao = ch["prefix"] == "faostat" and ch["last_year"] <= 2013 and any(
                (s.get("code") or "").startswith("fbsh") or "historic" in (s.get("label") or "").lower()
                for s in ch.get("series") or []
            )
            # A chart whose only long run is the FAO historic food balance (ends 2013)
            # is not a missed refresh. Say so. Other early endings still need a look.
            if historic_fao or (
                ch["prefix"] == "faostat"
                and ch["last_year"] == 2013
                and not any((s.get("ymax") or 0) > 2013 for s in ch.get("series") or [])
            ):
                ch["problems"].append({
                    "code": "HISTORIC_CUTOFF",
                    "detail": f"Last observation {ch['last']}. FAO's historic food-balance domain stops in 2013. "
                    "The current domain, where it exists, is a separate labelled series. This is not a missed refresh.",
                })
            else:
                ch["problems"].append({
                    "code": "STALE_VS_PEERS",
                    "detail": f"Last observation {ch['last']} ({ch['last_year']}). "
                    f"The 90th percentile for `{ch['prefix']}` charts is {p90}. "
                    "Confirm the source has nothing newer before treating this as a missed refresh. Do not delete the rows.",
                })

    # merged / no page
    live_ids = {e["chart_id"] for e in live}
    merged_rows = []
    for cid, r in sorted(registry.items()):
        if r["status"] != "merged":
            continue
        path = os.path.join(ROOT, "data/charts", folder(cid), "data.csv")
        n = 0
        y0 = y1 = None
        codes = []
        if os.path.exists(path):
            with open(path, newline="", encoding="utf-8") as f:
                for row in csv.DictReader(f):
                    n += 1
                    y = fnum(row.get("year"))
                    if y is None:
                        continue
                    y = int(y)
                    y0 = y if y0 is None else min(y0, y)
                    y1 = y if y1 is None else max(y1, y)
                    if len(codes) < 6 and (row.get("variant_code") or "") not in codes:
                        codes.append(row.get("variant_code") or "")
        parent = (r.get("merged_into") or "").strip()
        parent_has = None
        if parent:
            pp = os.path.join(ROOT, "data/charts", folder(parent), "data.csv")
            pcodes = set()
            if os.path.exists(pp):
                with open(pp, newline="", encoding="utf-8") as f:
                    for row in csv.DictReader(f):
                        pcodes.add(row.get("variant_code") or "")
                parent_has = bool(set(codes) & pcodes) if codes else False
        merged_rows.append({
            "chart_id": cid,
            "title": r.get("title"),
            "merged_into": parent or None,
            "notes": (r.get("notes") or "").split("||")[0].strip()[:280],
            "rows": n,
            "years": [y0, y1],
            "codes": codes,
            "on_disk": os.path.exists(path),
            "parent_has_codes": parent_has,
            "page": cid in live_ids,
        })

    # sitemap
    urls = []
    for loc in ("en", "fa"):
        urls.append(f"{BASE}/{loc}")
        urls.append(f"{BASE}/{loc}/charts")
    for e in live:
        for loc in ("en", "fa"):
            urls.append(f"{BASE}/{loc}/charts/{enc(e['chart_id'])}")

    out = {
        "live": len(live),
        "charts": charts,
        "merged": merged_rows,
        "sitemap_count": len(urls),
    }
    with open(os.path.join(TMP, "analysis.json"), "w", encoding="utf-8") as f:
        json.dump(out, f)
    with open(os.path.join(TMP, "to-render.jsonl"), "w", encoding="utf-8") as f:
        for job in render_jobs:
            f.write(json.dumps(job) + "\n")
    os.makedirs(os.path.join(ROOT, "audit"), exist_ok=True)
    with open(os.path.join(ROOT, "audit/sitemap-urls-before.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(urls) + "\n")

    # stdout summary
    pc = Counter()
    for ch in charts:
        for p in ch.get("problems") or []:
            pc[p["code"]] += 1
    print("live", len(live), "render_jobs", len(render_jobs), "merged", len(merged_rows), "sitemap", len(urls))
    print("problems", pc.most_common())
    return out


def assemble():
    with open(os.path.join(TMP, "analysis.json"), encoding="utf-8") as f:
        data = json.load(f)
    renders = {}
    rpath = os.path.join(TMP, "render.jsonl")
    if os.path.exists(rpath):
        with open(rpath, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    rec = json.loads(line)
                    renders[rec["id"]] = rec
    charts = data["charts"]
    pc = Counter()
    for ch in charts:
        for p in ch.get("problems") or []:
            pc[p["code"]] += 1
    render_fail = [cid for cid, r in renders.items() if not r.get("ok")]
    dated = []
    monthly = []
    for ch in charts:
        last = ch.get("last") or ""
        m = re.match(r"^((19|20)\d{2})(.*)$", last)
        if not m:
            continue
        dated.append((int(m.group(1)), last, ch["chart_id"]))
        if re.search(r"[/\-.]\d", m.group(3)):
            monthly.append((last, ch["chart_id"]))
    if dated:
        year_max = max(dated)
        newest = f"{year_max[1]} on `{year_max[2]}` (this max includes projection years)"
    else:
        newest = ""
    if monthly:
        freshest = max(monthly)
        newest += f". Latest sub-year label: {freshest[0]} on `{freshest[1]}`"

    def example(code, n=3):
        out = []
        for ch in charts:
            if any(p["code"] == code for p in ch.get("problems") or []):
                out.append(ch["chart_id"])
            if len(out) >= n:
                break
        return out

    lines = []
    w = lines.append
    w("# Chart audit")
    w("")
    w("Audit date: 2026-12-14. No chart data was changed for this file.")
    w("")
    w("## How a page is built")
    w("")
    w("The site serves a page only when `catalog/CHARTS_INDEX.json` marks the chart `materialized` and not `merged`. `web/src/lib/data/catalog.ts` (`getCatalog`) is that filter. This audit found "
      f"**{data['live']}** such pages. Each page is built twice, at `/en/charts/{{id}}` and `/fa/charts/{{id}}`.")
    w("")
    w("For each id the page reads `data/charts/<id>/meta.json` and `data.csv`. The folder name replaces `/` with `_` (`chartDir` in catalog.ts). `getChartData` drops any row whose year or value is not a finite number.")
    w("")
    w("`web/src/lib/data/payload.ts` (`buildChartPayload`) groups rows by `variant_code`. One variant is one entry in the measure dropdown. Countries are lines, not dropdown entries. If several rows share a country and a year, the last row wins on the annual axis. If `original_period_label` parses as a day, month, or quarter, and there are at least 24 such points and at least twice as many distinct times as years, the page switches to that sub-year axis (`buildSubYear`).")
    w("")
    w("`pickDefaultVariant` in `web/src/lib/charts/variant-labels.ts` selects the first variant whose code or label matches `parallel`, `black-market`, or `بازار آزاد`. Otherwise it selects the first variant in file order. The page then draws Iran only (`page.tsx`). Comparators start off.")
    w("")
    w("The dropdown text is `friendlyVariantLabel(variant_label)`. It does not read the `unit` column, the source, or the frequency. A handful of regexes rewrite FAO names and `current`/`constant` US$ and LCU. Constant US$ becomes \"US dollars, adjusted for inflation\" plus a base year when the raw label contains one. The comment above that regex says the method is the country's own price index, then the base-year exchange rate, never US CPI. The words on the page do not say that. Current and constant LCU become \"Rial\", including when the line on the chart is another country's currency.")
    w("")
    w("`web/src/lib/charts/line-option.ts` draws the chosen variant. Sub-year series are raw points with `sampling: \"lttb\"`. There is no monthly mean. For every non-negative series, `yMin` is 0. The initial HTML chart is `renderChartSvg` in `web/src/lib/charts/ssr.ts`: echarts SVG, 860 by 430, animation off. This audit rendered that SVG for every live page, Iran only (or every country when Iran is absent), default variant, same y-axis rule.")
    w("")
    w("The page shows source, year range, observation count, and citations. It does not show a methodology note for nominal versus real, the base year, the frequency, or the deflator. `meta.json` on disk has title, category, sources, row count, year range, countries, and citations. It does not have `last_updated`, `data_sha256`, `update_cadence`, or `method`. The JSON-LD `Dataset` on the page sets `creator` to the first citation's organisation and omits license, distribution, and a citation property. `web/src/lib/llms-text.ts` lists six featured charts, not every dataset. `web/src/app/sitemap.ts` emits no `lastModified`. `web/src/app/robots.ts` allows every user agent. Nothing in the chart page blocks crawlers.")
    w("")
    w("## Baseline")
    w("")
    w(f"- Live chart pages: {data['live']}")
    w(f"- Sitemap URLs this code would emit today: {data['sitemap_count']} (saved in `audit/sitemap-urls-before.txt`). That is 2 locales times (home, the chart index, and each live chart). The attributions pages are real routes and are not in the sitemap.")
    w(f"- Charts in `CHART_REGISTRY.csv` with status `merged`, and therefore no page: {len(data['merged'])}. Their CSV files are still on disk. See the last section.")
    w(f"- SVG renders completed: {len(renders)}. Failed or empty: {len(render_fail)}.")
    w(f"- Newest `original_period_label` or year seen on a live page: {newest}.")
    w("")
    w("## Main findings")
    w("")
    w("Counts are live pages. One page can be in more than one row.")
    w("")
    w("| Finding | Pages | Examples |")
    w("|---|---:|---|")
    for code, label in [
        ("DISTINCT_SERIES", "Different measures share one dropdown"),
        ("GRAFTED_SERIES", "A World Bank indicator code was appended to a non-WDI chart"),
        ("COMMODITY_BUNDLE", "Different commodities share one dropdown"),
        ("TITLE_WINDOW", "Title names a year window the CSV does not match"),
        ("HISTORIC_CUTOFF", "Ends in 2013 because it is FAO's historic food-balance domain"),
        ("SLICE_DROPDOWN", "Many slices (province, sector, age, agency) as variants"),
        ("NEAR_DUPLICATE", "Two series match within 2 percent"),
        ("NO_REAL_USD", "Nominal USD, no real series"),
        ("NO_REAL_LCU", "Nominal rial or local currency, no real series"),
        ("REAL_USD_DEFLATOR_UNNAMED", "Real USD series whose label does not name the deflator"),
        ("LCU_LABELLED_RIAL", "Local currency labelled \"Rial\" while comparators are on the page"),
        ("WRONG_DEFAULT", "Default variant is open, high, low, or a change, or area instead of production"),
        ("DAILY_NOISE", "Default view is a long daily series with no monthly aggregate"),
        ("AXIS_FLATTENS_INDEX", "Index drawn against zero"),
        ("MISSING_UNIT", "No unit in the column and none in the dropdown text"),
        ("YEAR_RANGE_MISMATCH", "meta.json year range disagrees with the CSV"),
        ("STALE_VS_PEERS", "Ends at least four years before peers from the same source"),
        ("SHARED_TITLE", "English title shared with another live page"),
        ("ROWS_DROPPED", "CSV has rows but the page drops all of them"),
        ("THIN", "Iran series shorter than four points, and not a closed historical window"),
        ("NO_IRAN_POINTS", "Iran listed, no numeric Iran rows"),
    ]:
        ex = ", ".join(f"`{i}`" for i in example(code))
        w(f"| {label} | {pc.get(code, 0)} | {ex} |")
    w("")
    w("### What should change, and what should not")
    w("")
    w("Nothing in this file has been applied.")
    w("")
    w("1. **Labels.** Every dropdown entry should state the measure, the unit, the currency, nominal or real, the base year when there is one, the frequency, and the source. The `unit` column is already on the row and is not shown. Constant US$ must not read as a generic \"adjusted for inflation\". Name the method: World Bank constant 2015 dollars (local prices, then the 2015 exchange rate) or BLS CPI-U, whichever series it is. Local currency should say \"local currency\" on a multi-country chart, and the Iran methodology note should say the Iranian line is rials.")
    w("")
    w("2. **Real series, added beside nominal, never instead of it.** Where a nominal USD series has no real sibling, add one deflated with BLS CPI-U (FRED `CPIAUCSL` in `data/raw/usa-fred-bea-bls/fred-macro-series/CPIAUCSL.csv`, annual average, 2015 = 100). Where a nominal rial or toman series has no real sibling, add one deflated with the Iranian CPI already in `data/processed/fx_cpi_lookup_irn.json` (2015 = 100; WDI `FP.CPI.TOTL` with the pre-1960 Bank Melli/CBI extension documented in `docs/bookkeeping.md`). Do not run Iran's CPI over another country's local currency. Do not replace a World Bank constant-dollar series with the US CPI series. Offer both, with the method in the label, on the page, and in `meta.json`.")
    w("")
    w("3. **Daily series.** Default the chart to a monthly mean of the level (the close, when open/high/low/close all exist). Keep the daily points one toggle away. Do not drop open, high, low, or the change series.")
    w("")
    w("4. **Defaults.** FAO production pages whose file order starts with area harvested open on area, not on production. The two live gold-coin pages open on the open price, not the close. The standalone daily dollar file also starts on the open, but that id is not a live page (see 5c). The live dollar page, `fx__official_vs_parallel_gap_irn`, already opens on `PARALLEL`.")
    w("")
    w("5. **Commodity bundles.** `pahlavi__imports_by_commodity_value_1956_59` and `pahlavi__exports_by_commodity_value_1956_59` put sugar, cotton, rice, and the rest in one dropdown. Give each commodity its own page, and leave the combined page up so the existing URL still works. Do not delete rows. Religion, region, province, and insurance-class breakdowns are not commodities. They stay one page.")
    w("")
    w("5b. **A grafted series.** `iran_sci1399__cpi_by_coicop_group_1390_1399` is a COICOP price index for SH1390-1399, and it also carries `FP.CPI.TOTL.ZG` (World Bank inflation, annual percent, 1960-2025). That one series is why `meta.json` says 1960-2025. Keep the inflation series. It should not be an unlabelled extra modality of the COICOP index. Move it only by giving it a label that states the measure, or by confirming it already lives on `wdi__FP.CPI.TOTL` (it does) and then documenting the duplicate. Do not drop the rows from this file until that duplicate is checked.")
    w("")
    w("5c. **Daily dollar page.** `iran_fx__usd_irr_parallel_rate_daily_2011_2026` is `merged` into `fx__official_vs_parallel_gap_irn`. The daily file is still on disk. The live page is the gap chart, whose default series is `PARALLEL` (daily, last point 2026/07/11). `web/src/lib/llms-text.ts` still lists the merged id under featured series, and that id is not in the sitemap. The fix is a redirect from the old id to the gap chart, and a featured link that points at a page that exists. Gold-coin pages are live and default to the open, not the close.")
    w("")
    w("6. **FAO area, yield, and production.** These are different series on one commodity page. A pass on 2026-07-14 split them into child pages and a later pass the same day folded the children back, with the note \"sub-measures are variants\". The registry still has those child ids as `merged`. Splitting them again would undo that decision. The safe fix is a dropdown that names the measure and the unit (hectares, kg per hectare, tonnes). Whether to publish the child pages again is a question below, not a change to make on a guess.")
    w("")
    w("7. **One blank page.** `iran_giews__cereal_import_requirements_2010_2027` has a CSV of crop-year rows (`2010/11`) and an empty `year` column. `getChartData` drops every row, so the page is blank. The render skipped it. Fill `year` from the crop year and keep the label. Do not delete the file.")
    w("")
    w("8. **Do not delete thin, stale-looking, or merged files.** Short series and unpublished merged charts stay on disk. Pages that already exist stay at the same URL. Of the 155 series that end years before their source-family peers, 149 are WDI indicators. That is mostly the source vintage for that indicator, not a file that failed to copy. Confirm against the World Bank before calling it a missed refresh.")
    w("")
    w("## Questions")
    w("")
    w("These are cases where two readings are plausible. The entries below describe them. They are not proposed as deletions or as silent splits.")
    w("")
    w("- Province, sector, age, and agency breakdowns (`SLICE_DROPDOWN`). One page per province would multiply URLs. Drawing every province as its own line would also change the chart. The entries recommend clearer labels and leave the structure alone until you say otherwise.")
    w("- FAO measure splits that were created and then recombined on 2026-07-14. Labels first. Republishing the child URLs needs an explicit yes, plus redirects if any of those URLs were ever public. They are not in today's sitemap.")
    w("- Which real USD series should be the default when both World Bank constant dollars and a BLS CPI-U series exist. Recommendation: keep the source series as the default, and put the US CPI series next to it, named as such.")
    w("- The zero y-axis was a deliberate fix so a small positive number does not look like zero (`line-option.ts`). It also flattens indexes that never approach zero. Recommendation: scale index charts to the data, and leave levels anchored at zero.")
    w("- 159 merged charts have no `merged_into` parent. Some are FAO series culled as empty, some are CIA and FRUS document tables the earlier doctrine treated as sources rather than measures, some are comparator history. The files are still in `data/charts/`. Putting the CIA one-offs back on the site would reverse that doctrine. Leaving the files in place, and not giving them URLs, is the recommendation until you say otherwise.")
    w("- Near-duplicate FAO historic and current series. The registry notes say the two FAO domains disagree where they overlap, and both were kept on purpose. A pair is flagged here only when Iran's overlapping years match within 2 percent. Even then, do not drop either series. Label the domain and the year span.")
    w("")
    w("## Render")
    w("")
    w("Each live page's default series was rendered with echarts 6.1.0 (the version in `web/package.json`), SVG SSR, 860 by 430, matching `page.tsx` and `ssr.ts`.")
    w(f"Empty or failed renders: {len(render_fail)}.")
    if render_fail[:12]:
        w("")
        w("Failed ids: " + ", ".join(f"`{i}`" for i in render_fail[:12]) + ("." if len(render_fail) <= 12 else f", and {len(render_fail) - 12} more."))
    w("")
    w("The render does not include the citation sidebar, the law and event markers, or the client-side zoom. It is the series the first HTML paint draws.")
    w("")
    w("## Live pages")
    w("")

    for ch in charts:
        if ch.get("missing_csv"):
            w(f"### `{ch['chart_id']}`")
            w("")
            w(f"- Title: {ch.get('title')}")
            w("- Problem: catalog lists this id and the CSV is missing, so the page cannot render.")
            w("- Fix: restore the CSV from history or drop the catalog row only after the file is accounted for. Not done in this audit.")
            w("")
            continue
        ren = renders.get(ch["chart_id"])
        w(f"### `{ch['chart_id']}`")
        w("")
        w(f"- Title: {ch.get('title')}")
        w(f"- Pages: `/en/charts/{enc(ch['chart_id'])}` and `/fa/charts/{enc(ch['chart_id'])}`")
        w(f"- Files: `{ch['csv']}`, `{ch['meta']}`")
        w(f"- Category: {ch.get('category')}. Source: {ch.get('source')}.")
        w(f"- meta.json year_range: {ch.get('year_range_meta')}. CSV years: {ch.get('data_years')}. Latest label: {ch.get('last')}.")
        default = ch.get("default") or ""
        dser = next((s for s in ch["series"] if s["code"] == default), None)
        if dser:
            ren_txt = "not rendered"
            if ren:
                ren_txt = f"SVG {'ok' if ren.get('ok') else 'EMPTY'}, {ren.get('paths')} paths, {ren.get('bytes')} bytes"
                if ren.get("error"):
                    ren_txt += f", error: {ren['error']}"
            w(f"- Page draws `{default}` (dropdown: \"{dser['display']}\"), unit column `{dser['unit'] or '(empty)'}`, {dser['freq']}, source `{dser['source']}`. Render: {ren_txt}.")
        w("- Series:")
        for s in ch["series"]:
            w(f"  - `{s['code']}` | {s['label']} | dropdown: \"{s['display']}\" | unit `{s['unit'] or '(empty)'}` | {s['freq']} | source `{s['source']}` | Iran points {s['iran_n']} | {s['ymin']}-{s['ymax']} | last {s['last']}")
        if ch["problems"]:
            w("- Problems:")
            for p in ch["problems"]:
                w(f"  - **{p['code']}.** {p['detail']}")
        else:
            w("- Problems: none specific to this page, beyond the site-wide gaps below.")
        w("- Site-wide gaps on this page: the dropdown does not assemble unit, nominal or real, base year, frequency, and source from the columns. There is no methodology note. `meta.json` has no `last_updated`, `data_sha256`, `update_cadence`, or `method`. JSON-LD is a partial Dataset. The sitemap entry has no `lastModified`.")
        w("- Fix, not applied: keep every series and this URL. Apply the label, metadata, and real-series rules in the summary where the problems name a missing real series or a misleading label. "
          "If the problem is `COMMODITY_BUNDLE`, add one page per commodity and keep this page. "
          "If the problem is `DISTINCT_SERIES` on an FAO production, trade, price, or consumption page, relabel the existing dropdown and do not split again unless the question above is answered yes. "
          "If the problem is `DAILY_NOISE` or `WRONG_DEFAULT`, change the default view only. "
          "If the problem is `SLICE_DROPDOWN`, relabel and wait. "
          "If the problem is `NEAR_DUPLICATE`, `THIN`, or `STALE_VS_PEERS`, keep the rows.")
        w("")

    w("## Charts with data and no page")
    w("")
    w("These ids are `status=merged` in `data/processed/CHART_REGISTRY.csv`. `getCatalog` skips them, so they are not in the sitemap and they have no URL. The CSV is still in `data/charts/` when `on disk` is yes. Do not delete these files. A merged id whose codes appear on the parent is still reachable as a series on that parent page. A merged id whose codes do not appear on the parent, or that has no parent, is only on disk.")
    w("")
    no_parent = sum(1 for m in data["merged"] if not m["merged_into"])
    not_on_parent = sum(1 for m in data["merged"] if m["merged_into"] and m["parent_has_codes"] is False)
    w(f"No parent named: {no_parent}. Parent named but these variant codes are not in the parent CSV: {not_on_parent}.")
    w("")
    for m in data["merged"]:
        w(f"### `{m['chart_id']}`")
        w("")
        w(f"- Title: {m['title']}")
        w(f"- File: `data/charts/{folder(m['chart_id'])}/data.csv` ({'present' if m['on_disk'] else 'MISSING'}), {m['rows']} rows, years {m['years']}.")
        w(f"- Series ids (first rows): {', '.join(m['codes']) or '(none)'}.")
        if m["merged_into"]:
            flag = "variant codes are on the parent page" if m["parent_has_codes"] else "variant codes are NOT on the parent page"
            w(f"- Merged into `{m['merged_into']}` ({flag}).")
        else:
            w("- Merged into: nothing. No page serves this file.")
        if m["notes"]:
            w(f"- Registry note: {m['notes']}")
        w("- Fix, not applied: keep the file. Do not invent a URL for the CIA, FRUS, and other document tables unless you want that doctrine reversed. Where a parent is named and the codes are missing from it, the parent page should gain this series as a labelled variant, or this id should become a page again, with the old id redirecting only if it was ever public. It is not in today's sitemap.")
        w("")

    text = "\n".join(lines)
    path = os.path.join(ROOT, "AUDIT-charts.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote", path, "lines", text.count(chr(10)) + 1, "chars", len(text))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "analyze"
    if cmd == "analyze":
        analyze()
    elif cmd == "assemble":
        assemble()
    else:
        raise SystemExit(f"unknown command {cmd}")


if __name__ == "__main__":
    main()
