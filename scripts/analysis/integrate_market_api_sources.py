#!/usr/bin/env python3
"""
integrate_market_api_sources.py -- add the navasan daily series to the FX and
gold-coin charts as an INDEPENDENT SECOND SOURCE (owner rule: same measure =>
multi-source on the existing chart, never a new chart).

navasan was cross-validated against the existing TGJU series on ~2,000 overlapping
days (median ratio 1.0002) -- they agree, so this is corroboration + coverage, not
a contested estimate. Both are kept as separately-labelled variants so the reader
can see two independent providers agreeing; TGJU stays the default.

Also appends the navasan citation to each chart. Idempotent (drops any previously
inserted navasan rows before re-adding).
"""
import csv, hashlib, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHARTS = os.path.join(ROOT, "data", "charts")
SERIES = os.path.join(ROOT, "data", "processed", "iran_api_market_series")
REG = os.path.join(ROOT, "data", "processed", "CHART_REGISTRY.csv")
csv.field_size_limit(sys.maxsize)

CITATION = {
    "source_org": "Navasan (nosan.tech) currency & gold API",
    "source_url": "http://api.navasan.tech/ohlcSearch/ (API key redacted)",
    "access_date": "2026-07-14",
    "time_range": "2019-2026",
}

# chart_id -> (series file, indicator_id in that file, new variant_code, variant_label)
JOBS = [
    ("fx__official_vs_parallel_gap_irn",
     "usd_irr_navasan_brsapi_cbi_2026.csv", "usd_irr_parallel_rate",
     "PARALLEL_NAVASAN", "Parallel rate (Navasan, independent source)"),
    ("iran_fx__gold_coin_bahar_azadi_price_daily_2013_2026",
     "gold_coin_bahar_azadi_navasan_brsapi_2026.csv", "gold_coin_bahar_azadi_price",
     "BAHAR_NAVASAN", "Bahar Azadi price (Navasan, independent source)"),
    ("iran_fx__gold_coin_emami_price_daily_2010_2026",
     "gold_coin_emami_navasan_brsapi_2026.csv", "gold_coin_emami_price",
     "EMAMI_NAVASAN", "Emami price (Navasan, independent source)"),
]


# Public TGJU history, applied onto the series the page already shows.
# Same source as the 2011-2026 daily rows. Not blended with Navasan or CBI.
TGJU_JOBS = [
    ("fx__official_vs_parallel_gap_irn", "usd_irr_tgju.csv", {
        "usd_irr_parallel_rate": "PARALLEL",
    }, "tgju:price_dollar_rl"),
    ("iran_fx__gold_coin_bahar_azadi_price_daily_2013_2026", "gold_coin_bahar_tgju.csv", {
        "gold_coin_bahar_azadi_price_open": "bahar_azadi_gold_coin_price_open",
        "gold_coin_bahar_azadi_price_low": "bahar_azadi_gold_coin_price_low",
        "gold_coin_bahar_azadi_price_high": "bahar_azadi_gold_coin_price_high",
        "gold_coin_bahar_azadi_price_close": "bahar_azadi_gold_coin_price_close",
    }, "tgju:sekeb"),
    ("iran_fx__gold_coin_emami_price_daily_2010_2026", "gold_coin_emami_tgju.csv", {
        "gold_coin_emami_price_open": "emami_gold_coin_price_open",
        "gold_coin_emami_price_low": "emami_gold_coin_price_low",
        "gold_coin_emami_price_high": "emami_gold_coin_price_high",
        "gold_coin_emami_price_close": "emami_gold_coin_price_close",
    }, "tgju:sekee"),
]
CATALOG = os.path.join(ROOT, "catalog", "CHARTS_INDEX.json")


def rel_change(old, new):
    old, new = float(old), float(new)
    if old == 0:
        return 0.0 if new == 0 else 999.0
    return abs(new - old) / abs(old)


def is_outlier(prev, new):
    if prev in (0, None) or new in (0, None):
        return False
    ratio = float(new) / float(prev)
    return ratio > 5 or ratio < 0.2


def apply_tgju():
    """Append TGJU dates the chart does not have. Hold a revision above 1%."""
    failed = False
    for cid, fn, fields, source in TGJU_JOBS:
        cpath = os.path.join(CHARTS, cid, "data.csv")
        spath = os.path.join(SERIES, fn)
        if not (os.path.exists(cpath) and os.path.exists(spath)):
            print(f"FAIL: missing {cid} or {fn}")
            failed = True
            continue
        with open(cpath, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            cols = reader.fieldnames
            rows = list(reader)
        have = {}
        last = {}
        for r in rows:
            period = (r.get("original_period_label") or "").strip()
            code = r.get("variant_code")
            if code not in fields.values() or not period:
                continue
            have[(code, period)] = r
            prev = last.get(code)
            if prev is None or period > prev[0]:
                last[code] = (period, r.get("value"))
        sample = {code: next(r for r in rows if r.get("variant_code") == code)
                  for code in fields.values()}
        incoming = []
        for s in csv.DictReader(open(spath, newline="", encoding="utf-8")):
            code = fields.get(s.get("indicator_id"))
            if not code:
                continue
            date = (s.get("date") or "").strip().replace("-", "/")
            val = (s.get("value") or "").strip()
            if not date or not val:
                continue
            incoming.append((date, code, val))
        incoming.sort()
        added_rows = []
        held = 0
        skipped_outlier = 0
        newest = None
        for date, code, val in incoming:
            newest = date if newest is None or date > newest else newest
            number = float(val)
            stored = f"{number:.1f}" if number == int(number) else val
            existing = have.get((code, date))
            if existing is not None:
                change = rel_change(existing.get("value") or "0", stored)
                if change <= 1e-6:
                    continue
                if change > 0.01:
                    held += 1
                    print(f"  REVISION HELD {cid} {code} {date}: kept {existing.get('value')} (new {stored} is {change:.1%})")
                    continue
                existing["value"] = stored
                continue
            prev = last.get(code)
            if prev and prev[0] < date and is_outlier(prev[1], stored):
                skipped_outlier += 1
                print(f"  OUTLIER HELD {cid} {code} {date}: {stored} vs {prev[1]} on {prev[0]}")
                continue
            base = sample[code]
            row = {c: "" for c in cols}
            row.update({
                "country_iso3": "IRN",
                "country_name": "Iran",
                "year": date[:4],
                "value": stored,
                "unit": base.get("unit", ""),
                "variant_code": code,
                "variant_label": base.get("variant_label", ""),
                "source_dataset": source,
                "original_period_label": date,
            })
            added_rows.append(row)
            rows.append(row)
            have[(code, date)] = row
            if last.get(code) is None or date > last[code][0]:
                last[code] = (date, stored)
        if added_rows:
            with open(cpath, "rb+") as raw:
                raw.seek(-1, os.SEEK_END)
                if raw.read(1) != b"\n":
                    raw.write(b"\n")
            with open(cpath, "a", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=cols, lineterminator="\n")
                writer.writerows(added_rows)
        added = len(added_rows)
        for code in fields.values():
            if code != "PARALLEL" and not code.endswith("_close"):
                continue
            if newest and (last.get(code) or ("",))[0] < newest:
                print(f"FAIL: {cid} {code} still ends before TGJU {newest}")
                failed = True
        mp = os.path.join(CHARTS, cid, "meta.json")
        if added and os.path.exists(mp):
            meta = json.load(open(mp, encoding="utf-8"))
            labels = [r.get("original_period_label") or "" for r in rows
                      if len(r.get("original_period_label") or "") == 10]
            if labels:
                meta["last_updated"] = max(labels)
            meta["n_rows"] = len(rows)
            meta["data_sha256"] = hashlib.sha256(open(cpath, "rb").read()).hexdigest()
            for cit in meta.get("citations") or []:
                if str(cit.get("source_org", "")).startswith("TGJU"):
                    cit["access_date"] = "2026-12-15"
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(meta, f, ensure_ascii=False, indent=2)
                f.write("\n")
        print(f"  {cid}: +{added} TGJU rows, revisions_held={held}, outliers_held={skipped_outlier}")
    if os.path.exists(CATALOG):
        catalog = json.load(open(CATALOG, encoding="utf-8"))
        touched = {job[0] for job in TGJU_JOBS}
        for entry in catalog:
            if entry.get("chart_id") not in touched:
                continue
            for cit in entry.get("citations") or []:
                if str(cit.get("source_org", "")).startswith("TGJU"):
                    cit["access_date"] = "2026-12-15"
        with open(CATALOG, "w", encoding="utf-8") as f:
            json.dump(catalog, f, indent=2, ensure_ascii=False)
    return 1 if failed else 0


def main():
    if apply_tgju():
        sys.exit(1)
    with open(REG, newline="", encoding="utf-8") as f:
        rd = csv.DictReader(f)
        fields = rd.fieldnames
        regrows = list(rd)
    registry_before = json.dumps(regrows, ensure_ascii=False)

    for cid, fn, ind, vcode, vlabel in JOBS:
        cpath = os.path.join(CHARTS, cid, "data.csv")
        spath = os.path.join(SERIES, fn)
        if not (os.path.exists(cpath) and os.path.exists(spath)):
            print(f"  !! skip {cid} (missing chart or series)")
            continue

        with open(cpath, newline="", encoding="utf-8") as f:
            rd = csv.DictReader(f)
            cols = rd.fieldnames
            original = list(rd)
        rows = [r for r in original if r.get("variant_code") != vcode]  # idempotent
        before = len(rows)

        added = 0
        seen = set()
        for s in csv.DictReader(open(spath, newline="", encoding="utf-8")):
            if s.get("indicator_id") != ind:
                continue
            # prefer the daily ohlcSearch close rows; skip the single /latest/ snapshot dupes
            date = (s.get("date") or "").strip()
            val = (s.get("value") or "").strip()
            if not date or not val or date in seen:
                continue
            seen.add(date)
            year = date[:4]
            # match the existing TGJU period-label format on these charts (YYYY/MM/DD)
            date = date.replace("-", "/")
            row = {c: "" for c in cols}
            row.update({
                "country_iso3": "IRN", "country_name": "Iran", "year": year,
                "value": val, "unit": s.get("unit", ""),
                "variant_code": vcode, "variant_label": vlabel,
                "source_dataset": "navasan-api",
            })
            if "original_period_label" in cols:
                row["original_period_label"] = date
            rows.append(row)
            added += 1

        def sig(items):
            return sorted(
                (r.get("variant_code"), r.get("original_period_label"), r.get("year"),
                 r.get("value"), r.get("source_dataset"))
                for r in items
            )
        if sig(rows) == sig(original):
            print(f"  {cid}: navasan unchanged")
            continue

        with open(cpath, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=cols)
            w.writeheader()
            w.writerows(rows)

        # citation + meta
        mp = os.path.join(CHARTS, cid, "meta.json")
        if os.path.exists(mp):
            meta = json.load(open(mp, encoding="utf-8"))
            cits = meta.get("citations") or []
            if not any(c.get("source_org", "").startswith("Navasan") for c in cits):
                cits.append(CITATION)
            meta["citations"] = cits
            meta["n_rows"] = len(rows)
            with open(mp, "w", encoding="utf-8") as f:
                json.dump(meta, f, ensure_ascii=False, indent=2)
                f.write("\n")

        for r in regrows:
            if r["chart_id"] == cid:
                try:
                    cj = json.loads(r["citations_json"]) if r["citations_json"] else []
                except Exception:
                    cj = []
                if not any(c.get("source_org", "").startswith("Navasan") for c in cj):
                    cj.append(CITATION)
                    r["citations_json"] = json.dumps(cj, ensure_ascii=False)
                alt = r.get("alt_sources") or ""
                if "navasan" not in alt:
                    r["alt_sources"] = (alt + "|navasan-api").strip("|")

        print(f"  {cid}: +{added} navasan rows (chart {before} -> {len(rows)})")

    if json.dumps(regrows, ensure_ascii=False) != registry_before:
        with open(REG, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            w.writerows(regrows)
    print("done")


if __name__ == "__main__":
    main()
