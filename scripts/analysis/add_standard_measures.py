#!/usr/bin/env python3
"""Add standard measures from series already in the repo.

Nothing is deleted. A new variant is appended. An existing wrong scale or
label is corrected in place only where the audit named that cell.
"""
import csv
import json
import os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHARTS = os.path.join(ROOT, "data", "charts")


def load(cid):
    path = os.path.join(CHARTS, cid, "data.csv")
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return path, reader.fieldnames, list(reader)


def save(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def has(rows, code):
    return any(r.get("variant_code") == code for r in rows)


def wid_percent():
    jobs = {
        "wid__income_share_top1": ("Top 1% pre-tax income share", "sptinc999j"),
        "wid__income_share_top10": ("Top 10% pre-tax income share", "sptinc999j"),
        "wid__wealth_share_top1": ("Top 1% wealth share", "shweal999j"),
        "wid__wealth_share_top10": ("Top 10% wealth share", "shweal999j"),
    }
    for cid, (label, prefer) in jobs.items():
        path, fields, rows = load(cid)
        if has(rows, prefer + "_pct"):
            print(cid, "percent already present")
            continue
        added = []
        for r in rows:
            if r["variant_code"] != prefer:
                continue
            row = dict(r)
            row["variant_code"] = prefer + "_pct"
            row["variant_label"] = label
            row["unit"] = "percent"
            row["value"] = f"{float(r['value']) * 100:.6f}"
            added.append(row)
        save(path, fields, rows + added)
        print(cid, "+", len(added), "percent rows")


def m2_scale():
    cid = "iran_monetary__liquidity_m2_monetary_base_2000_2023"
    path, fields, rows = load(cid)
    n = 0
    for r in rows:
        # The stored figure is already in billions. Only the label said million.
        if r["unit"] == "million US$" and r["variant_code"].endswith("usd_real_2015"):
            r["unit"] = "billion US$"
            r["variant_label"] = r["variant_label"].replace("real 2015 US$", "billion 2015 US$")
            n += 1
    save(path, fields, rows)
    print("m2 rescaled", n)


def annual_parallel():
    path, _, rows = load("fx__official_vs_parallel_gap_irn")
    by = defaultdict(list)
    for r in rows:
        if r["variant_code"] != "PARALLEL":
            continue
        label = r.get("original_period_label") or ""
        if len(label) < 8:
            continue
        by[r["year"]].append(float(r["value"]))
    return {y: sum(v) / len(v) for y, v in by.items() if v}


def parallel_gdp(rates):
    cid = "wdi__NY.GDP.MKTP"
    path, fields, rows = load(cid)
    if has(rows, "GDP_PARALLEL_USD"):
        print("parallel gdp already present")
        return
    added = []
    for r in rows:
        if r["variant_code"] != "NY.GDP.MKTP.CN" or r["country_iso3"] != "IRN":
            continue
        rate = rates.get(r["year"])
        if not rate:
            continue
        row = dict(r)
        row["variant_code"] = "GDP_PARALLEL_USD"
        row["variant_label"] = "GDP at the parallel market rate, current US dollars"
        row["unit"] = "current US$"
        row["value"] = f"{float(r['value']) / rate:.4f}"
        row["source_dataset"] = "computed: LCU divided by the annual mean parallel rate"
        added.append(row)
    save(path, fields, rows + added)
    print("parallel gdp", len(added))


def bilateral(rates):
    defl = json.load(open(os.path.join(ROOT, "data/processed/deflators_annual.json"), encoding="utf-8"))
    us = defl["us_cpi_u"]["index"]
    ir = defl["iran_cpi"]["index"]
    if "2015" not in rates or "2015" not in us or "2015" not in ir:
        print("bilateral skipped, missing 2015")
        return
    cid = "wdi__PX.REX"
    path, fields, rows = load(cid)
    for r in rows:
        if r["variant_code"] == "PX.REX.REER":
            r["variant_label"] = "Real effective exchange rate, official rate (2010 = 100)"
            r["unit"] = "index, 2010 = 100"
    if not has(rows, "PARALLEL_REAL_BILATERAL"):
        e2015, us2015, ir2015 = rates["2015"], us["2015"], ir["2015"]
        for year, e in sorted(rates.items()):
            if year not in us or year not in ir:
                continue
            index = (e / e2015) * (us[year] / us2015) / (ir[year] / ir2015) * 100
            rows.append({
                "country_iso3": "IRN",
                "country_name": "Iran",
                "year": year,
                "value": f"{index:.4f}",
                "unit": "index, 2015 = 100",
                "variant_code": "PARALLEL_REAL_BILATERAL",
                "variant_label": "Real bilateral price of the US dollar, parallel rate (2015 = 100)",
                "source_dataset": "computed: parallel rate, Iran CPI, US CPI",
            })
    save(path, fields, rows)
    print("reer labeled, bilateral added")


def m2_ratios():
    cid = "iran_monetary__liquidity_m2_monetary_base_2000_2023"
    path, fields, rows = load(cid)
    if has(rows, "M2_PCT_GDP"):
        print("m2 ratios already present")
        return
    gdp_path, _, gdp_rows = load("wdi__NY.GDP.MKTP")
    gdp = {
        r["year"]: float(r["value"])
        for r in gdp_rows
        if r["variant_code"] == "NY.GDP.MKTP.CN" and r["country_iso3"] == "IRN"
    }
    added = []
    for r in rows:
        if r["variant_code"] != "liquidity_m2_billion_rials":
            continue
        g = gdp.get(r["year"])
        if not g:
            continue
        m2 = float(r["value"]) * 1e9
        share = m2 / g * 100
        vel = g / m2
        base = dict(r)
        a = dict(base)
        a.update(variant_code="M2_PCT_GDP", variant_label="M2 as a percent of calendar-year GDP",
                 unit="percent", value=f"{share:.4f}",
                 source_dataset="computed: year-end M2 rials / GDP in rials")
        b = dict(base)
        b.update(variant_code="VELOCITY", variant_label="Income velocity of M2",
                 unit="GDP rials per rial of M2", value=f"{vel:.6f}",
                 source_dataset="computed: GDP in rials / year-end M2 rials")
        added.extend([a, b])
    # Iranian year on the point. The file's Gregorian year is the year the
    # fiscal year starts (Iranian year + 621) for flows and the end year for
    # this March stock, which is already the later year.
    for r in rows:
        if not (r.get("original_period_label") or "").strip():
            r["original_period_label"] = f"stock, March {r['year']}"
    save(path, fields, rows + added)
    print("m2 ratios", len(added))


def budget():
    cid = "iranplanbudgetorg__annual_budget_law_totals"
    path, fields, rows = load(cid)
    gdp = {
        r["year"]: float(r["value"])
        for r in load("wdi__NY.GDP.MKTP")[2]
        if r["variant_code"] == "NY.GDP.MKTP.CN" and r["country_iso3"] == "IRN"
    }
    for r in rows:
        if r["variant_code"] in ("revenue_rials", "expenditure_rials"):
            r["variant_label"] = "Budget law, resources = uses, not an outturn"
        elif "real 2015" in r["variant_label"]:
            r["variant_label"] = "Budget law in 2015 US dollars, resources = uses, not an outturn"
        # Flow convention: Gregorian year on the file is Iranian year + 621.
        ir = int(r["year"]) - 621
        r["original_period_label"] = f"Iranian year {ir} (starts March {r['year']})"
    if not has(rows, "BUDGET_PCT_GDP"):
        added = []
        for r in rows:
            if r["variant_code"] != "revenue_rials":
                continue
            g = gdp.get(r["year"])
            if not g:
                continue
            row = dict(r)
            row.update(
                variant_code="BUDGET_PCT_GDP",
                variant_label="Budget law as a percent of calendar-year GDP, not an outturn",
                unit="percent",
                value=f"{float(r['value']) / g * 100:.4f}",
                source_dataset="computed: budget-law rials / GDP in rials, same stored year",
            )
            added.append(row)
        rows.extend(added)
        print("budget pct", len(added))
    save(path, fields, rows)


def oil():
    cid = "owid__oil_production_volume"
    path, fields, rows = load(cid)
    for r in rows:
        r["unit"] = "TWh"
        r["variant_label"] = "Oil production, energy content"
    save(path, fields, rows)
    print("oil labeled TWh", len(rows))


def official_regimes():
    cid = "fx__official_vs_parallel_gap_irn"
    path, fields, rows = load(cid)
    if has(rows, "OFFICIAL_PREFERENTIAL"):
        print("regimes already present")
        return
    added = []
    for r in rows:
        if r["variant_code"] != "OFFICIAL":
            continue
        r["variant_label"] = "Official and preferential rates, spliced across regimes"
        year = int(float(r["year"]))
        if year <= 1949:
            code, label = "OFFICIAL_IFS", "Official parity, IMF historical series"
        elif year <= 2017:
            code, label = "OFFICIAL_WDI", "Official commercial rate, World Bank"
        else:
            code, label = "OFFICIAL_PREFERENTIAL", "Preferential official rate"
        row = dict(r)
        row["variant_code"] = code
        row["variant_label"] = label
        added.append(row)
    save(path, fields, rows + added)
    print("official regimes", len(added))


def main():
    wid_percent()
    m2_scale()
    rates = annual_parallel()
    parallel_gdp(rates)
    bilateral(rates)
    m2_ratios()
    budget()
    oil()
    official_regimes()
    print("done")


if __name__ == "__main__":
    main()
