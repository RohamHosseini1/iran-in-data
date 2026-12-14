#!/usr/bin/env python3
"""Gate a market refresh before it is committed.

Checks, in order:
  schema: country, date or year, and a numeric value
  toman/rial: when the same day has both units, the rial figure is about 10 times the toman figure
  outlier: within one indicator, a step larger than 5x the previous observation
  revision: an existing date whose value moved by more than 1 percent versus git HEAD

Exit 1 on failure. Never prints secrets.
"""
from __future__ import annotations

import csv
import os
import subprocess
import sys

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def fail(msg: str) -> None:
    print("VALIDATION FAIL:", msg)
    sys.exit(1)


def rows_of(path: str):
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        return fields, list(reader)


def check_schema(path: str, fields, rows) -> None:
    if "value" not in fields:
        fail(f"{path} has no value column")
    if "country_iso3" not in fields and "country" not in fields:
        fail(f"{path} has no country column")
    if "date" not in fields and "year" not in fields:
        fail(f"{path} has no date or year column")
    for row in rows:
        raw = (row.get("value") or "").strip()
        if not raw:
            continue
        try:
            float(raw)
        except ValueError:
            fail(f"{path} has a non-numeric value")


def check_toman_rial(path: str, rows) -> None:
    by_day = {}
    for row in rows:
        unit = (row.get("unit") or "").lower()
        stamp = (row.get("date") or row.get("year") or "").strip()
        indicator = row.get("indicator_id") or row.get("variant_code") or ""
        try:
            value = float(row.get("value") or "")
        except ValueError:
            continue
        kind = "toman" if "toman" in unit else "rial" if "rial" in unit else ""
        if not kind:
            continue
        by_day.setdefault((indicator, stamp), {})[kind] = value
    for (indicator, stamp), pair in by_day.items():
        if "toman" not in pair or "rial" not in pair or pair["toman"] == 0:
            continue
        ratio = pair["rial"] / pair["toman"]
        if not 8 <= ratio <= 12:
            fail(
                f"{path} {indicator} {stamp}: rial/toman ratio is {ratio:.2f}, expected about 10"
            )


def check_outliers(path: str, rows) -> None:
    series = {}
    for row in rows:
        key = (
            row.get("indicator_id") or row.get("variant_code") or "",
            row.get("country_iso3") or "",
        )
        stamp = (row.get("date") or row.get("year") or "").strip()
        try:
            value = float(row.get("value") or "")
        except ValueError:
            continue
        series.setdefault(key, []).append((stamp, value))
    for key, points in series.items():
        points.sort()
        prev = None
        for stamp, value in points:
            if prev and prev[1] not in (0, None) and value not in (0, None):
                ratio = value / prev[1]
                if ratio > 5 or ratio < 0.2:
                    fail(
                        f"{path} {key[0]} jumped from {prev[1]} on {prev[0]} to {value} on {stamp}"
                    )
            prev = (stamp, value)


def head_rows(path: str):
    rel = os.path.relpath(path, ROOT)
    try:
        raw = subprocess.check_output(["git", "show", f"HEAD:{rel}"], cwd=ROOT)
    except subprocess.CalledProcessError:
        return {}
    text = raw.decode("utf-8", errors="replace").splitlines()
    if not text:
        return {}
    reader = csv.DictReader(text)
    out = {}
    for row in reader:
        key = (
            row.get("indicator_id") or row.get("variant_code") or "",
            row.get("country_iso3") or "",
            (row.get("date") or row.get("year") or "").strip(),
        )
        out[key] = row.get("value") or ""
    return out


def check_revisions(path: str, rows) -> None:
    previous = head_rows(path)
    if not previous:
        return
    for row in rows:
        key = (
            row.get("indicator_id") or row.get("variant_code") or "",
            row.get("country_iso3") or "",
            (row.get("date") or row.get("year") or "").strip(),
        )
        old = previous.get(key)
        new = row.get("value") or ""
        if old is None or old == "" or new == "" or old == new:
            continue
        try:
            old_n, new_n = float(old), float(new)
        except ValueError:
            fail(f"{path} revised a non-numeric value at {key}")
        if old_n == 0:
            continue
        if abs(new_n - old_n) / abs(old_n) > 0.01:
            fail(
                f"{path} revised {key[0]} {key[2]} from {old} to {new} (more than 1 percent)"
            )


def main() -> None:
    targets = [p for p in sys.argv[1:] if not p.startswith("-")]
    if not targets:
        print("VALIDATION OK: no files passed")
        return
    for path in targets:
        if not os.path.isfile(path):
            fail(f"missing file {path}")
        fields, rows = rows_of(path)
        check_schema(path, fields, rows)
        check_toman_rial(path, rows)
        check_outliers(path, rows)
        check_revisions(path, rows)
    print("VALIDATION OK")


if __name__ == "__main__":
    main()
