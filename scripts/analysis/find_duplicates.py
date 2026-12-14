#!/usr/bin/env python3
"""Find duplicate series across and within chart pages.

A duplicate is the same indicator, the same source, and the same unit, with
identical or contained values. The same name from two sources, with different
numbers, is not a duplicate.

Writes /tmp/dup-report.json. Does not change data.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
from collections import defaultdict

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHARTS = os.path.join(ROOT, "data", "charts")


def sig(value: str) -> str:
    try:
        number = float(value)
    except ValueError:
        return value
    return f"{number:.8g}"


def load_index():
    with open(os.path.join(ROOT, "catalog/CHARTS_INDEX.json"), encoding="utf-8") as f:
        idx = json.load(f)
    live = []
    for entry in idx:
        if not entry.get("materialized"):
            continue
        if entry.get("status") == "merged" and entry.get("merged_into"):
            continue
        live.append(entry)
    return live


def series_of(chart_id: str):
    path = os.path.join(CHARTS, chart_id.replace("/", "_"), "data.csv")
    if not os.path.isfile(path):
        return []
    buckets = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            code = row.get("variant_code") or ""
            bucket = buckets.setdefault(code, {
                "code": code,
                "label": row.get("variant_label") or "",
                "unit": (row.get("unit") or "").strip(),
                "source": (row.get("source_dataset") or "").strip(),
                "points": {},
            })
            year = (row.get("year") or "").strip()
            period = (row.get("original_period_label") or "").strip()
            key = (row.get("country_iso3") or "", year or period)
            bucket["points"][key] = sig(row.get("value") or "")
    out = []
    for bucket in buckets.values():
        items = tuple(sorted(bucket["points"].items()))
        digest = hashlib.sha256(repr(items).encode()).hexdigest()[:16]
        years = []
        for (iso, stamp), _value in items:
            head = stamp[:4]
            if head.isdigit():
                years.append(int(head))
        out.append({
            "chart_id": chart_id,
            "code": bucket["code"],
            "label": bucket["label"],
            "unit": bucket["unit"],
            "source": bucket["source"],
            "n": len(items),
            "year_min": min(years) if years else None,
            "year_max": max(years) if years else None,
            "hash": digest,
            "points": dict(items),
        })
    return out


def main():
    live = load_index()
    all_series = []
    for entry in live:
        all_series.extend(series_of(entry["chart_id"]))
    by_hash = defaultdict(list)
    for series in all_series:
        if series["n"] < 3:
            continue
        by_hash[series["hash"]].append(series)

    exact_pages = []
    for digest, group in by_hash.items():
        charts = {s["chart_id"] for s in group}
        if len(charts) < 2:
            continue
        exact_pages.append({
            "hash": digest,
            "n": group[0]["n"],
            "unit": group[0]["unit"],
            "sources": sorted({s["source"] for s in group}),
            "members": [
                {
                    "chart_id": s["chart_id"],
                    "code": s["code"],
                    "label": s["label"][:80],
                    "source": s["source"],
                    "years": [s["year_min"], s["year_max"]],
                }
                for s in group
            ],
        })

    within = []
    by_chart = defaultdict(list)
    for series in all_series:
        by_chart[series["chart_id"]].append(series)
    for chart_id, group in by_chart.items():
        hashes = defaultdict(list)
        for series in group:
            if series["n"] < 3:
                continue
            hashes[series["hash"]].append(series)
        for digest, members in hashes.items():
            if len(members) < 2:
                continue
            within.append({
                "chart_id": chart_id,
                "hash": digest,
                "n": members[0]["n"],
                "unit": members[0]["unit"],
                "sources": sorted({m["source"] for m in members}),
                "codes": [m["code"] for m in members],
                "labels": [m["label"][:80] for m in members],
            })

    # Same code and source, different hash: not a duplicate. Record as a question
    # only when the code is shared and the overlap disagrees.
    by_code = defaultdict(list)
    for series in all_series:
        if series["n"] < 3 or not series["code"]:
            continue
        by_code[(series["code"], series["source"], series["unit"])].append(series)
    disagreed = []
    for key, group in by_code.items():
        charts = {s["chart_id"] for s in group}
        hashes = {s["hash"] for s in group}
        if len(charts) < 2 or len(hashes) < 2:
            continue
        disagreed.append({
            "code": key[0],
            "source": key[1],
            "unit": key[2],
            "charts": sorted(charts),
            "hashes": len(hashes),
        })

    report = {
        "pages_checked": len(live),
        "series_checked": len(all_series),
        "exact_cross_page_groups": len(exact_pages),
        "within_page_groups": len(within),
        "same_code_disagreed": len(disagreed),
        "exact_pages": exact_pages,
        "within": within,
        "disagreed": disagreed,
    }
    out = "/tmp/dup-report.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(
        f"pages {len(live)} series {len(all_series)} "
        f"exact_groups {len(exact_pages)} within {len(within)} disagreed {len(disagreed)}"
    )
    print("wrote", out)


if __name__ == "__main__":
    main()
