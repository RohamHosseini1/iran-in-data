"""Apply new observations to an existing chart without deleting anything.

A revision larger than 1 percent is not written. The caller records it.
A new point more than five times the previous observation is not written.
Smaller revisions are applied. Source labels, units, and variant codes stay.
"""
from __future__ import annotations

import csv
import hashlib
import json
import os

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CHARTS = os.path.join(ROOT, "data", "charts")


def chart_csv(chart_id: str) -> str:
    return os.path.join(CHARTS, chart_id.replace("/", "_"), "data.csv")


def chart_meta(chart_id: str) -> str:
    return os.path.join(CHARTS, chart_id.replace("/", "_"), "meta.json")


def live_ids(prefix: str) -> list[str]:
    with open(os.path.join(ROOT, "catalog/CHARTS_INDEX.json"), encoding="utf-8") as f:
        index = json.load(f)
    out = []
    for entry in index:
        if not entry.get("materialized"):
            continue
        if entry.get("status") == "merged" and entry.get("merged_into"):
            continue
        if entry["chart_id"].startswith(prefix):
            out.append(entry["chart_id"])
    return out


def read_chart(chart_id: str):
    path = chart_csv(chart_id)
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    return path, fields, rows


def stamp(row: dict) -> str:
    return (row.get("year") or row.get("original_period_label") or "").strip()


def key_of(row: dict):
    return (
        row.get("variant_code") or "",
        row.get("country_iso3") or "",
        stamp(row),
    )


def rel_change(old: str, new: str) -> float | None:
    try:
        old_n, new_n = float(old), float(new)
    except (TypeError, ValueError):
        return None
    if old_n == 0:
        return None if new_n == 0 else 1.0
    return abs(new_n - old_n) / abs(old_n)


def previous_value(rows: list[dict], variant: str, country: str, year: str) -> str | None:
    best = None
    for row in rows:
        if row.get("variant_code") != variant or row.get("country_iso3") != country:
            continue
        mark = stamp(row)
        if mark < year and (best is None or mark > best[0]):
            best = (mark, row.get("value") or "")
    return None if best is None else best[1]


def apply_points(chart_id: str, incoming: list[dict], summary: dict) -> int:
    """incoming rows use the chart's columns. Returns the number of rows written."""
    path, fields, rows = read_chart(chart_id)
    existing = {key_of(row): row for row in rows}
    added = []
    revised = 0
    for point in incoming:
        point = {field: point.get(field, "") for field in fields}
        key = key_of(point)
        if not key[0] or not key[2] or not (point.get("value") or "").strip():
            continue
        have = existing.get(key)
        if have is None:
            prev = previous_value(rows, key[0], key[1], key[2])
            if prev not in (None, ""):
                try:
                    base = float(prev)
                    ratio = float(point["value"]) / base if base != 0 else None
                except ValueError:
                    ratio = None
                if ratio is not None and (ratio > 5 or ratio < 0.2):
                    summary["failures"].append(
                        f"{chart_id} {key[0]} {key[1]} {key[2]} outlier {point['value']} vs {prev}"
                    )
                    continue
            added.append(point)
            existing[key] = point
            rows.append(point)
            continue
        change = rel_change(have.get("value") or "", point.get("value") or "")
        if change is None or change < 1e-6:
            continue
        if change > 0.01:
            summary["revisions"].append(
                f"{chart_id} {key[0]} {key[1]} {key[2]} kept {have.get('value')} source {point.get('value')} ({change:.1%})"
            )
            continue
        have["value"] = point["value"]
        revised += 1
    if not added and revised == 0:
        return 0
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fields})
    refresh_meta(chart_id, rows)
    summary["new_rows"] += len(added)
    summary["charts_written"] += 1
    return len(added) + revised


def refresh_meta(chart_id: str, rows: list[dict]) -> None:
    path = chart_meta(chart_id)
    if not os.path.isfile(path):
        return
    with open(path, encoding="utf-8") as f:
        meta = json.load(f)
    years = [stamp(row)[:4] for row in rows if stamp(row)[:4].isdigit()]
    if years:
        meta["last_updated"] = max(years)
        meta["year_range"] = [str(min(int(y) for y in years)), str(max(int(y) for y in years))]
    meta["n_rows"] = len(rows)
    raw = open(chart_csv(chart_id), "rb").read()
    meta["data_sha256"] = hashlib.sha256(raw).hexdigest()
    with open(path, "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False, indent=2)
        f.write("\n")


def blank_summary(source: str) -> dict:
    return {
        "source": source,
        "series_checked": 0,
        "new_rows": 0,
        "revisions": [],
        "failures": [],
        "charts_written": 0,
    }


def print_summary(summary: dict) -> None:
    print(
        f"{summary['source']}: series_checked={summary['series_checked']} "
        f"new_rows={summary['new_rows']} charts_written={summary['charts_written']} "
        f"revisions_flagged={len(summary['revisions'])} failures={len(summary['failures'])}"
    )
    for line in summary["revisions"][:30]:
        print("  revision", line)
    if len(summary["revisions"]) > 30:
        print(f"  ... {len(summary['revisions']) - 30} more revisions")
    for line in summary["failures"][:30]:
        print("  failure", line)
    if len(summary["failures"]) > 30:
        print(f"  ... {len(summary['failures']) - 30} more failures")
