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


def row_key(row: dict):
    return (
        row.get("indicator_id") or row.get("variant_code") or "",
        row.get("country_iso3") or "",
        (row.get("date") or row.get("year") or "").strip(),
    )


def head_values(path: str) -> dict[tuple, set[str]]:
    rel = os.path.relpath(path, ROOT)
    try:
        raw = subprocess.check_output(
            ["git", "show", f"HEAD:{rel}"], cwd=ROOT, stderr=subprocess.DEVNULL
        )
    except subprocess.CalledProcessError:
        return {}
    text = raw.decode("utf-8", errors="replace").splitlines()
    if not text:
        return {}
    out: dict[tuple, set[str]] = {}
    for row in csv.DictReader(text):
        out.setdefault(row_key(row), set()).add(row.get("value") or "")
    return out


def head_rows(path: str):
    """Last value per key. Kept for the daily market files, which have one row per key."""
    values = head_values(path)
    return {key: next(iter(vals)) for key, vals in values.items() if vals}


def check_revisions(path: str, rows, known: dict[tuple, set[str]] | None = None) -> None:
    previous = known if known is not None else {k: {v} for k, v in head_rows(path).items()}
    if not previous:
        return
    for row in rows:
        key = row_key(row)
        new = row.get("value") or ""
        olds = previous.get(key)
        if not olds or new == "" or new in olds:
            continue
        try:
            new_n = float(new)
            old_ns = [float(old) for old in olds if old != ""]
        except ValueError:
            fail(f"{path} revised a non-numeric value at {key}")
        close = False
        for old_n in old_ns:
            if old_n == 0:
                close = new_n == 0
                continue
            if abs(new_n - old_n) / abs(old_n) <= 0.01:
                close = True
        if not close and old_ns:
            fail(
                f"{path} revised {key[0]} {key[1]} {key[2]} from {old_ns[0]} to {new} (more than 1 percent)"
            )


def changed_rows(path: str, rows: list[dict]) -> list[dict]:
    """Rows that are new or revised relative to git HEAD. The archive is not re-tried."""
    previous = head_values(path)
    if not previous:
        return rows
    changed = []
    for row in rows:
        new = row.get("value") or ""
        olds = previous.get(row_key(row))
        if olds is None or new not in olds:
            changed.append(row)
    return changed


def check_outliers_against(path: str, rows: list[dict], focus: list[dict]) -> None:
    """Only a step that lands on a new or revised point can fail the file."""
    focus_keys = {
        (
            row.get("indicator_id") or row.get("variant_code") or "",
            row.get("country_iso3") or "",
            (row.get("date") or row.get("year") or "").strip(),
        )
        for row in focus
    }
    series: dict[tuple, list] = {}
    for row in rows:
        key = (row.get("indicator_id") or row.get("variant_code") or "", row.get("country_iso3") or "")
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
                landed = (*key, stamp) in focus_keys
                if landed and (ratio > 5 or ratio < 0.2):
                    fail(
                        f"{path} {key[0]} jumped from {prev[1]} on {prev[0]} to {value} on {stamp}"
                    )
            prev = (stamp, value)


def git_changed_csvs() -> list[str]:
    raw = subprocess.check_output(["git", "diff", "--name-only", "-z", "--", "data/charts"], cwd=ROOT)
    return [path for path in raw.decode("utf-8").split("\0") if path.endswith("data.csv")]


def main() -> None:
    changed_only = "--changed-only" in sys.argv
    if "--from-git" in sys.argv:
        targets = git_changed_csvs()
    else:
        targets = [p for p in sys.argv[1:] if not p.startswith("-")]
    if not targets:
        print("VALIDATION OK: no files passed")
        return
    for path in targets:
        if not os.path.isfile(path):
            fail(f"missing file {path}")
        fields, rows = rows_of(path)
        check_schema(path, fields, rows)
        known = head_values(path) if changed_only else None
        focus = changed_rows(path, rows) if changed_only else rows
        # A small revision of an old point should not be judged against a
        # historical jump. Outliers are only for years that were not in HEAD.
        new_points = [row for row in focus if known is not None and row_key(row) not in known] if changed_only else focus
        check_toman_rial(path, new_points if changed_only else focus)
        if changed_only:
            check_outliers_against(path, rows, new_points)
        else:
            check_outliers(path, rows)
        check_revisions(path, focus if changed_only else rows, known)
    print("VALIDATION OK")


if __name__ == "__main__":
    main()
