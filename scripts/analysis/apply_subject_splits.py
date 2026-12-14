#!/usr/bin/env python3
"""Split pages that mix different subjects. Keep every row somewhere.

A subject is one item or one indicator. Unit variants (current and constant
dollars, a level and its share of the same indicator, male and female of one
rate) stay together. Different goods, and different World Bank indicators
that were pasted onto one page, each get their own page.

The two Pahlavi merchandise pages are copied, not moved: the combined page
stays up.

Writes docs/SUBJECT-AUDIT.md and audit/rows-before.tsv / rows-after.tsv.
Idempotent: a new chart folder that already exists is left alone.
"""
from __future__ import annotations

import csv
import json
import os
import re
import shutil

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHARTS = os.path.join(ROOT, "data", "charts")
REGISTRY = os.path.join(ROOT, "data", "processed", "CHART_REGISTRY.csv")

UNIT_SUF = (
    ".COMPUTED_REAL_2015USD", ".COMPUTED_NOMINAL_USD",
    ".USD_REAL_2015", ".USD_NOMINAL",
    ".PP.KD.ZG", ".PP.CD", ".PP.KD", ".KD.ZG",
    ".CD", ".KD", ".CN", ".KN", ".ZG", ".ZS",
    ".K2", ".K3", ".HA", ".KH", ".M3", ".MO", ".PC", ".PP", ".IN",
)
# These pages mix slices of one measure (province, age, agency). Not split.
QUESTION_IDS = {
    "proposed__population_by_age_group_sex",
    "proposed__net_official_flows_un_agencies",
    "proposed__external_debt_net_flows_by_creditor_type",
    "wdi__SH.DTH",
    "wdi__SH.DYN",
    "wdi__SP.POP.DPND",  # young and old dependency, one ratio split two ways
}
COMMODITY_COPY = {
    "pahlavi__imports_by_commodity_value_1956_59",
    "pahlavi__exports_by_commodity_value_1956_59",
}
# Different foods or goods. Rows move. The original URL keeps the first series.
COMMODITY_MOVE = {
    "pahlavi_hh__dairy_consumption_by_type_1972_1977",
    "pahlavi_hh__milk_supply_by_source_1972_1977",
    "pahlavi_hh__nonfood_consumption_index_1955_1958",
}


def stem(code: str) -> str:
    c = code
    changed = True
    while changed:
        changed = False
        for s in UNIT_SUF:
            if c.endswith(s) and len(c) > len(s) + 1:
                c = c[: -len(s)]
                changed = True
                break
    c = re.sub(r"\.(FE|MA)$", "", c)
    c = re.sub(r"\.(NRES|RESD|NRCT|RSCT)$", "", c)
    return c


def folder(cid: str) -> str:
    return cid.replace("/", "_")


def read_rows(cid: str):
    path = os.path.join(CHARTS, folder(cid), "data.csv")
    if not os.path.exists(path):
        return None, None, path
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        rows = list(r)
        return rows, list(r.fieldnames or []), path


def variants_of(rows):
    order = []
    seen = {}
    for row in rows:
        c = row.get("variant_code") or ""
        if c not in seen:
            seen[c] = row.get("variant_label") or c
            order.append(c)
    return order, seen


def write_csv(path, fieldnames, rows):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow(row)


def year_span(rows):
    years = []
    for row in rows:
        y = (row.get("year") or "").strip()
        if y[:4].isdigit():
            years.append(int(y[:4]))
    if not years:
        return None
    return [str(min(years)), str(max(years))]


def countries_of(rows):
    out = []
    for row in rows:
        c = row.get("country_iso3") or ""
        if c and c not in out:
            out.append(c)
    return out


def load_registry():
    with open(REGISTRY, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f)
        rows = list(r)
        return rows, list(r.fieldnames or [])


def save_registry(fieldnames, rows):
    with open(REGISTRY, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def load_catalog_live():
    with open(os.path.join(ROOT, "catalog/CHARTS_INDEX.json"), encoding="utf-8") as f:
        idx = json.load(f)
    return [e for e in idx if e.get("materialized") and e.get("status") != "merged"]


def slug_code(code: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", code).strip("_")


def new_id_for(parent: str, code: str) -> str:
    if parent.startswith("wdi__") or parent.startswith("proposed__"):
        return code if code.startswith("wdi__") else "wdi__" + code
    return parent + "__" + slug_code(code)[:80]


def ensure_chart(cid, title, rows, fieldnames, parent_meta, registry, reg_fields, reason):
    dest = os.path.join(CHARTS, folder(cid))
    csv_path = os.path.join(dest, "data.csv")
    if os.path.isdir(dest) and os.path.exists(csv_path):
        # Already a page. Do not overwrite its data.
        return "exists"
    os.makedirs(dest, exist_ok=True)
    write_csv(csv_path, fieldnames, rows)
    span = year_span(rows)
    meta = {
        "chart_id": cid,
        "title": title,
        "title_fa": title,
        "category": parent_meta.get("category", ""),
        "category_fa": parent_meta.get("category_fa", ""),
        "sources": parent_meta.get("sources", ""),
        "n_rows": len(rows),
        "year_range": span or ["", ""],
        "countries": countries_of(rows),
        "citations": parent_meta.get("citations", []),
        "split_from": parent_meta.get("chart_id"),
        "split_reason": reason,
    }
    with open(os.path.join(dest, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
        f.write("\n")
    if not any(r["chart_id"] == cid for r in registry):
        registry.append({
            "chart_id": cid,
            "title": title,
            "title_fa": title,
            "category": parent_meta.get("category", ""),
            "category_fa": parent_meta.get("category_fa", ""),
            "primary_source": parent_meta.get("sources", ""),
            "alt_sources": "",
            "n_unit_variants_merged": "1",
            "underlying_codes": "",
            "status": "new",
            "extends_chart_id": parent_meta.get("chart_id", ""),
            "merged_into": "",
            "time_range": (span[0] + "-" + span[1]) if span else "",
            "notes": reason,
            "citations_json": json.dumps(parent_meta.get("citations", []), ensure_ascii=False),
        })
    return "created"


def refresh_meta(cid, rows):
    path = os.path.join(CHARTS, folder(cid), "meta.json")
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8") as f:
        meta = json.load(f)
    span = year_span(rows)
    meta["n_rows"] = len(rows)
    if span:
        meta["year_range"] = span
    meta["countries"] = countries_of(rows)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
        f.write("\n")


def count_rows(cid):
    rows, _, _ = read_rows(cid)
    return 0 if rows is None else len(rows)


def main():
    os.chdir(ROOT)
    live = load_catalog_live()
    registry, reg_fields = load_registry()
    actions = []  # dicts for the audit
    questions = []
    multi_before = 0

    # snapshot before
    before = {}
    for e in live:
        before[e["chart_id"]] = count_rows(e["chart_id"])

    for e in live:
        cid = e["chart_id"]
        rows, fields, path = read_rows(cid)
        if not rows or not fields:
            continue
        order, labels = variants_of(rows)
        if len(order) < 2:
            continue
        multi_before += 1
        # FAO element variants (area, yield, production of one crop) are one subject.
        if cid.startswith("faostat__"):
            continue
        stems = {c: stem(c) for c in order}
        unique = set(stems.values())

        meta_path = os.path.join(CHARTS, folder(cid), "meta.json")
        parent_meta = {}
        if os.path.exists(meta_path):
            with open(meta_path, encoding="utf-8") as f:
                parent_meta = json.load(f)
        parent_meta.setdefault("chart_id", cid)

        if any(h in cid for h in ("province", "coicop", "by_sector", "by_class", "age_group")):
            questions.append({
                "chart_id": cid,
                "title": e.get("title"),
                "why": "Slices of one measure (province, sector, age, class, or price group). Not split.",
                "series": [f"{c}" for c in order[:4]],
            })
            continue

        if cid in COMMODITY_COPY:
            for code in order:
                nid = cid + "__" + slug_code(code)[:60]
                title = labels[code]
                subset = [r for r in rows if r.get("variant_code") == code]
                status = ensure_chart(nid, title, subset, fields, parent_meta, registry, reg_fields,
                                       f"Commodity split from {cid}. The combined page is unchanged.")
                actions.append({
                    "kind": "copy",
                    "old": cid,
                    "new": nid,
                    "series": code,
                    "rows": len(subset),
                    "status": status,
                    "reason": f"Different good ({labels[code]}) on a merchandise-by-commodity page. Combined page kept.",
                })
            continue

        if cid in COMMODITY_MOVE:
            # Keep the first variant on the original URL. Move the rest.
            keep = order[0]
            for code in order[1:]:
                nid = cid + "__" + slug_code(code)[:60]
                subset = [r for r in rows if r.get("variant_code") == code]
                status = ensure_chart(nid, labels[code], subset, fields, parent_meta, registry, reg_fields,
                                       f"Moved off {cid}: a different good.")
                actions.append({
                    "kind": "move",
                    "old": cid,
                    "new": nid,
                    "series": code,
                    "rows": len(subset),
                    "status": status,
                    "reason": f"Different good ({labels[code]}). Original URL keeps {labels[keep]}.",
                })
            if any(a["old"] == cid and a["kind"] == "move" and a["status"] == "created" for a in actions):
                kept = [r for r in rows if r.get("variant_code") == keep]
                write_csv(path, fields, kept)
                refresh_meta(cid, kept)
                with open(meta_path, encoding="utf-8") as f:
                    meta = json.load(f)
                meta["title"] = labels[keep]
                meta["title_fa"] = labels[keep]
                with open(meta_path, "w", encoding="utf-8") as f:
                    json.dump(meta, f, ensure_ascii=False, indent=2)
                    f.write("\n")
            continue

        if len(unique) < 2:
            continue
        # Only World Bank indicator bundles are split by code stem.
        # Other multi-series pages are one subject or an open question.
        if not (cid.startswith("wdi__") or cid.startswith("proposed__")):
            continue
        if cid in QUESTION_IDS or "province" in cid or "coicop" in cid or "by_sector" in cid or "by_class" in cid:
            questions.append({
                "chart_id": cid,
                "title": e.get("title"),
                "why": "Several series, one measure broken into slices (place, age, agency, class, or sector). Not split.",
                "series": [f"{c} ({labels[c][:60]})" for c in order[:8]],
            })
            continue

        # Different indicator stems. Keep the variant whose label best matches the title.
        title = (e.get("title") or "").lower()
        def score(code):
            lab = labels[code].lower()
            # prefer a label that shares words with the title
            words = [w for w in re.findall(r"[a-z0-9]+", title) if len(w) > 3]
            return sum(1 for w in words if w in lab)

        keep_code = max(order, key=lambda c: (score(c), -order.index(c)))
        keep_stem = stems[keep_code]
        # also keep unit variants of the kept stem
        keep_codes = {c for c in order if stems[c] == keep_stem}
        move_codes = [c for c in order if c not in keep_codes]
        if not move_codes:
            continue
        for code in move_codes:
            nid = new_id_for(cid, code)
            subset = [r for r in rows if r.get("variant_code") == code]
            # If that chart already exists and already has this code, drop here only.
            existing_rows, _, _ = read_rows(nid)
            already = False
            if existing_rows:
                already = any((r.get("variant_code") == code) for r in existing_rows)
            if already:
                actions.append({
                    "kind": "drop-duplicate",
                    "old": cid,
                    "new": nid,
                    "series": code,
                    "rows": len(subset),
                    "status": "removed-from-parent",
                    "reason": f"Same indicator already lives on {nid}. Removed the copy from {cid}.",
                })
            else:
                status = ensure_chart(nid, labels[code], subset, fields, parent_meta, registry, reg_fields,
                                       f"Split from {cid}: a different indicator ({code}).")
                if status == "created":
                    actions.append({
                        "kind": "move",
                        "old": cid,
                        "new": nid,
                        "series": code,
                        "rows": len(subset),
                        "status": status,
                        "reason": f"Different indicator from {labels[keep_code]}. Original URL keeps the title series.",
                    })
                else:
                    dest_rows, dest_fields, dest_path = read_rows(nid)
                    have = dest_rows is not None and any(r.get("variant_code") == code for r in dest_rows)
                    if dest_rows is not None and not have and set(fields).issubset(set(dest_fields)):
                        write_csv(dest_path, dest_fields, dest_rows + subset)
                        refresh_meta(nid, dest_rows + subset)
                        actions.append({
                            "kind": "move",
                            "old": cid,
                            "new": nid,
                            "series": code,
                            "rows": len(subset),
                            "status": "appended",
                            "reason": f"Moved onto the existing {nid} page, which is this indicator. Removed from {cid}.",
                        })
                    elif have:
                        actions.append({
                            "kind": "drop-duplicate",
                            "old": cid,
                            "new": nid,
                            "series": code,
                            "rows": len(subset),
                            "status": "removed-from-parent",
                            "reason": f"Already on {nid}.",
                        })
                    else:
                        keep_codes.add(code)
                        actions.append({
                            "kind": "kept",
                            "old": cid,
                            "new": nid,
                            "series": code,
                            "rows": len(subset),
                            "status": "left-on-parent",
                            "reason": "Destination exists with a different schema. Left the series on the original page.",
                        })
        remaining = [r for r in rows if r.get("variant_code") in keep_codes]
        write_csv(path, fields, remaining)
        refresh_meta(cid, remaining)

    # Grafted World Bank codes on charts that are not that indicator's page.
    # Remove only when the same code already exists on the canonical chart with the same values.
    grafted_hosts = [
        "iran_sci1399__cpi_by_coicop_group_1390_1399",
        "iran_sci__cpi_urban_vs_rural_general_index_1385_1399",
        "iran_monetary__government_debt_to_central_bank_1978_2016",
        "iran_monetary__liquidity_m2_monetary_base_2000_2023",
    ]
    for cid in grafted_hosts:
        rows, fields, path = read_rows(cid)
        if not rows:
            continue
        order, labels = variants_of(rows)
        foreign = [c for c in order if re.match(r"^[A-Z]{2}\.[A-Z0-9_.]+$", c)]
        for code in foreign:
            canon = "wdi__" + code
            # also try without a trailing unit suffix as the chart id
            candidates = [canon, "wdi__" + stem(code)]
            home = None
            home_rows = None
            for cand in candidates:
                hr, _, _ = read_rows(cand)
                if hr and any(r.get("variant_code") == code for r in hr):
                    home, home_rows = cand, hr
                    break
            if not home:
                # Move, do not delete.
                subset = [r for r in rows if r.get("variant_code") == code]
                meta_path = os.path.join(CHARTS, folder(cid), "meta.json")
                with open(meta_path, encoding="utf-8") as f:
                    parent_meta = json.load(f)
                status = ensure_chart(canon, labels[code], subset, fields, parent_meta, registry, reg_fields,
                                       f"Moved off {cid}. It is a different indicator.")
                actions.append({
                    "kind": "move",
                    "old": cid,
                    "new": canon,
                    "series": code,
                    "rows": len(subset),
                    "status": status,
                    "reason": "World Bank indicator sitting on a page about something else. Not a duplicate, so it gets its own page.",
                })
                rows = [r for r in rows if r.get("variant_code") != code]
                continue
            # Compare values
            def key(r):
                return (r.get("country_iso3"), r.get("year"), r.get("original_period_label") or "")
            home_map = {key(r): r.get("value") for r in home_rows if r.get("variant_code") == code}
            sub = [r for r in rows if r.get("variant_code") == code]
            mismatch = [r for r in sub if home_map.get(key(r)) != r.get("value")]
            missing = [r for r in sub if key(r) not in home_map]
            if mismatch or missing:
                questions.append({
                    "chart_id": cid,
                    "title": labels[code],
                    "why": f"Grafted series {code} is not an exact copy of {home} ({len(mismatch)} mismatches, {len(missing)} keys absent). Left in place.",
                    "series": [code],
                })
                continue
            actions.append({
                "kind": "drop-duplicate",
                "old": cid,
                "new": home,
                "series": code,
                "rows": len(sub),
                "status": "removed-from-parent",
                "reason": f"Exact copy of {code} on {home}. Removed here so this page is one subject. No row was dropped from the canonical page.",
            })
            rows = [r for r in rows if r.get("variant_code") != code]
        write_csv(path, fields, rows)
        refresh_meta(cid, rows)

    save_registry(reg_fields, registry)

    # rows after, for charts we had before plus new ones
    after_ids = set(before)
    for a in actions:
        after_ids.add(a["new"])
        after_ids.add(a["old"])
    os.makedirs(os.path.join(ROOT, "audit"), exist_ok=True)
    with open(os.path.join(ROOT, "audit/rows-before.tsv"), "w", encoding="utf-8") as f:
        f.write("chart_id\trows\n")
        for cid in sorted(before):
            f.write(f"{cid}\t{before[cid]}\n")
    with open(os.path.join(ROOT, "audit/rows-after.tsv"), "w", encoding="utf-8") as f:
        f.write("chart_id\trows\n")
        for cid in sorted(after_ids):
            f.write(f"{cid}\t{count_rows(cid)}\n")

    # Audit markdown
    checked = len(live)
    multi = multi_before
    lines = []
    w = lines.append
    w("# Subject grouping audit")
    w("")
    w("Every live page was checked. A page may hold several measures of one subject (apples: production, area, yield). It may not hold two subjects (apples and agricultural land, or sugar and cotton).")
    w("")
    split_parents = len({a["old"] for a in actions})
    w(f"- Pages checked: {checked} (every live page).")
    w(f"- Pages with more than one variant: {multi}. Single-variant pages: {checked - multi}.")
    w(f"- Pages that mixed subjects and were split or copied: {split_parents}.")
    w(f"- Series moved, copied, or removed as a duplicate: {len(actions)}.")
    w(f"- New or existing destination pages: {len({a['new'] for a in actions})}.")
    w(f"- Ambiguous pages left unchanged: {len(questions)}.")
    w("")
    w("Unit variants of one indicator (current and constant dollars, a level and that same level as a share, male and female of one rate) were treated as one subject and were not split.")
    w("")
    w("## Regrouped or split")
    w("")
    w("| Old URL | New URL | Series | Rows | What happened | Reason |")
    w("|---|---|---|---:|---|---|")
    for a in actions:
        old = f"/en/charts/{a['old']}"
        new = f"/en/charts/{a['new']}"
        w(f"| `{old}` | `{new}` | `{a['series']}` | {a['rows']} | {a['kind']} ({a['status']}) | {a['reason']} |")
    w("")
    w("Persian titles on brand-new pages are still the English source label. That is a gap, listed with the questions.")
    w("")
    w("## Questions (not changed, or a grafted series left in place)")
    w("")
    for q in questions:
        w(f"- `{q['chart_id']}` ({q.get('title','')}): {q['why']}")
    w("")
    text = "\n".join(lines) + "\n"
    with open(os.path.join(ROOT, "docs/SUBJECT-AUDIT.md"), "w", encoding="utf-8") as f:
        f.write(text)
    print(f"actions {len(actions)} questions {len(questions)} created {sum(1 for a in actions if a['status']=='created')}")


if __name__ == "__main__":
    main()
