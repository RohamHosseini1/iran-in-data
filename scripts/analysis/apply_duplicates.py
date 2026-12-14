#!/usr/bin/env python3
"""Merge pages that are the same series, and drop a copied series from a second page.

The canonical page keeps the union of the rows. A page that becomes only a
copy is marked merged and redirected. A page that still has its own series
keeps its URL; only the copied rows leave it.

Does not touch look-alike pages whose numbers differ.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os
from urllib.parse import quote

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHARTS = os.path.join(ROOT, "data", "charts")
REGISTRY = os.path.join(ROOT, "data", "processed", "CHART_REGISTRY.csv")

# Whole pages whose every series is the same data. First id is canonical.
PAGE_REDIRECTS = [
    ("faostat__Aquatic Products, Other__trade", "faostat__Aquatic Plants__trade"),
    ("faostat__Treenuts__trade", "faostat__Nuts and products__trade"),
    ("faostat__Offals__trade", "faostat__Offals, Edible__trade"),
    ("faostat__Peas, dry__production__area_harvested", "faostat__Peas, dry__production"),
    ("faostat__Peas, dry__production__yield", "faostat__Peas, dry__production"),
    ("faostat__Peas, dry__production__production", "faostat__Peas, dry__production"),
]

# One copied series. The canonical page already has it. The others lose only that code.
SERIES_DROPS = [
    (
        "qcl:Producing Animals/Slaughtered",
        "faostat__Meat of buffalo, fresh or chilled__production",
        [
            "faostat__Buffalo fat, unrendered__production",
            "faostat__Edible offal of buffalo, fresh, chilled or frozen__production",
            "faostat__Raw hides and skins of buffaloes__production",
        ],
    ),
    (
        "qcl:Producing Animals/Slaughtered",
        "faostat__Meat of cattle with the bone, fresh or chilled__production",
        [
            "faostat__Cattle fat, unrendered__production",
            "faostat__Edible offal of cattle, fresh, chilled or frozen__production",
            "faostat__Raw hides and skins of cattle__production",
        ],
    ),
    (
        "qcl:Producing Animals/Slaughtered",
        "faostat__Meat of goat, fresh or chilled__production",
        [
            "faostat__Edible offal of goat, fresh, chilled or frozen__production",
            "faostat__Raw hides and skins of goats or kids__production",
        ],
    ),
    (
        "qcl:Producing Animals/Slaughtered",
        "faostat__Meat of pig with the bone, fresh or chilled__production",
        [
            "faostat__Fat of pigs__production",
            "faostat__Edible offal of pigs, fresh, chilled or frozen__production",
        ],
    ),
    (
        "qcl:Producing Animals/Slaughtered",
        "faostat__Meat of sheep, fresh or chilled__production",
        [
            "faostat__Sheep fat, unrendered__production",
            "faostat__Edible offal of sheep, fresh, chilled or frozen__production",
            "faostat__Raw hides and skins of sheep or lambs__production",
        ],
    ),
    (
        "qcl:Producing Animals/Slaughtered",
        "faostat__Meat of camels, fresh or chilled__production",
        [
            "faostat__Fat of camels__production",
            "faostat__Edible offals of camels and other camelids, fresh, chilled or frozen__production",
        ],
    ),
]

INSURANCE_CODES = ["GFDD.DI.09", "GFDD.DI.10", "GFDD.DI.11"]
INSURANCE_CANON = "iran_insurance__market_earned_premium_incurred_loss_1379_1391"
INSURANCE_OTHER = "iran_insurance__market_direct_premium_1379_1384"


def folder(cid: str) -> str:
    return os.path.join(CHARTS, cid.replace("/", "_"))


def read_csv(cid: str):
    path = os.path.join(folder(cid), "data.csv")
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader), list(reader.fieldnames or []), path


def write_csv(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def point_hash(rows, code: str) -> str:
    pts = []
    for row in rows:
        if row.get("variant_code") != code:
            continue
        pts.append((
            row.get("country_iso3") or "",
            (row.get("year") or row.get("original_period_label") or "").strip(),
            row.get("value") or "",
        ))
    return hashlib.sha256(repr(tuple(sorted(pts))).encode()).hexdigest()


def refresh_meta(cid: str, rows):
    path = os.path.join(folder(cid), "meta.json")
    meta = json.load(open(path, encoding="utf-8"))
    raw = open(os.path.join(folder(cid), "data.csv"), "rb").read()
    years = []
    for row in rows:
        head = (row.get("year") or "")[:4]
        if head.isdigit():
            years.append(int(head))
    meta["n_rows"] = len(rows)
    if years:
        meta["year_range"] = [str(min(years)), str(max(years))]
    meta["data_sha256"] = hashlib.sha256(raw).hexdigest()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
        f.write("\n")


def load_registry():
    with open(REGISTRY, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        return list(reader), list(reader.fieldnames or [])


def save_registry(fields, rows):
    with open(REGISTRY, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def mark_merged(registry, old: str, new: str, note: str):
    for row in registry:
        if row["chart_id"] == old:
            row["status"] = "merged"
            row["merged_into"] = new
            row["notes"] = note


def add_redirects(pairs):
    lines = []
    for old, new in pairs:
        for loc in ("en", "fa"):
            src = quote(old, safe="-_.!~*'()")
            dst = quote(new, safe="-_.!~*'()")
            lines.append(f"/{loc}/charts/{src} /{loc}/charts/{dst} 301")
    path = os.path.join(ROOT, "web/public/_redirects")
    text = open(path, encoding="utf-8").read()
    marker = "# duplicate-page redirects"
    block = marker + "\n" + "\n".join(lines) + "\n"
    if marker in text:
        head = text.split(marker)[0].rstrip() + "\n\n"
        text = head + block
    else:
        text = text.rstrip() + "\n\n" + block
    open(path, "w", encoding="utf-8").write(text)
    vercel_path = os.path.join(ROOT, "web/vercel.json")
    vercel = json.load(open(vercel_path, encoding="utf-8"))
    existing = {(r["source"], r["destination"]) for r in vercel.get("redirects", [])}
    for old, new in pairs:
        for loc in ("en", "fa"):
            src = "/" + loc + "/charts/" + quote(old, safe="-_.!~*'()")
            dst = "/" + loc + "/charts/" + quote(new, safe="-_.!~*'()")
            if (src, dst) not in existing:
                vercel.setdefault("redirects", []).append({
                    "source": src,
                    "destination": dst,
                    "permanent": True,
                })
                existing.add((src, dst))
    with open(vercel_path, "w", encoding="utf-8") as f:
        json.dump(vercel, f)
        f.write("\n")
    return len(lines)


def main():
    actions = []
    registry, fields = load_registry()

    for old, new in PAGE_REDIRECTS:
        mark_merged(registry, old, new, f"Duplicate of {new}. Redirected.")
        actions.append({
            "kind": "page",
            "old": old,
            "new": new,
            "rows_removed": 0,
            "note": "Same series, same source, same unit. Canonical already holds the rows. Old file kept on disk.",
        })

    for code, canon, others in SERIES_DROPS:
        canon_rows, _, _ = read_csv(canon)
        canon_hash = point_hash(canon_rows, code)
        for other in others:
            rows, csv_fields, path = read_csv(other)
            if point_hash(rows, code) != canon_hash:
                actions.append({
                    "kind": "skipped",
                    "old": other,
                    "new": canon,
                    "rows_removed": 0,
                    "note": f"{code} is not an exact copy. Left in place.",
                })
                continue
            kept = [r for r in rows if r.get("variant_code") != code]
            removed = len(rows) - len(kept)
            write_csv(path, csv_fields, kept)
            refresh_meta(other, kept)
            actions.append({
                "kind": "series",
                "old": other,
                "new": canon,
                "rows_removed": removed,
                "note": f"Removed copied {code}. The meat page keeps those rows. This page keeps its own product series.",
            })

    # World Bank GFDD rows copied onto two insurance pages.
    canon_rows, canon_fields, canon_path = read_csv(INSURANCE_CANON)
    other_rows, other_fields, other_path = read_csv(INSURANCE_OTHER)
    canon_index = {
        (r.get("variant_code"), r.get("country_iso3"), r.get("year"), r.get("original_period_label") or ""): r
        for r in canon_rows
    }
    extra = []
    for row in other_rows:
        if row.get("variant_code") not in INSURANCE_CODES:
            continue
        key = (row.get("variant_code"), row.get("country_iso3"), row.get("year"), row.get("original_period_label") or "")
        have = canon_index.get(key)
        if have is None:
            extra.append(row)
        elif have.get("value") != row.get("value"):
            raise SystemExit(f"GFDD value clash on {key}")
    if extra:
        write_csv(canon_path, canon_fields, canon_rows + extra)
        refresh_meta(INSURANCE_CANON, canon_rows + extra)
    kept = [r for r in other_rows if r.get("variant_code") not in INSURANCE_CODES]
    write_csv(other_path, other_fields, kept)
    refresh_meta(INSURANCE_OTHER, kept)
    actions.append({
        "kind": "series",
        "old": INSURANCE_OTHER,
        "new": INSURANCE_CANON,
        "rows_removed": len(other_rows) - len(kept),
        "note": f"GFDD.DI.09/10/11 copied onto both insurance pages. Kept on the longer page. Added {len(extra)} missing rows there first.",
    })

    save_registry(fields, registry)
    n_redir = add_redirects(PAGE_REDIRECTS)
    print(f"actions {len(actions)} redirects {n_redir}")
    for action in actions:
        print(f"  {action['kind']} {action['old']} -> {action['new']} removed {action['rows_removed']}")


if __name__ == "__main__":
    main()
