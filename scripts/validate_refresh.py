#!/usr/bin/env python3
"""Gate a data refresh. Exit 1 when a check fails. Never prints secrets."""
from __future__ import annotations

import csv
import os
import sys

csv.field_size_limit(10**9)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REQUIRED = ["country_iso3", "year", "value"]


def fail(msg: str) -> None:
    print("VALIDATION FAIL:", msg)
    sys.exit(1)


def check_schema(path: str) -> None:
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        missing = [c for c in REQUIRED if c not in fields]
        if missing:
            fail(f"{path} missing columns {missing}")
        prev = None
        for row in reader:
            raw = (row.get("value") or "").strip()
            if not raw:
                continue
            try:
                value = float(raw)
            except ValueError:
                fail(f"{path} non-numeric value")
            if prev is not None and prev != 0 and value != 0:
                ratio = value / prev
                if ratio > 8 or ratio < 0.125:
                    fail(f"{path} outlier ratio {ratio:.2f} against the previous row")
            prev = value


def main() -> None:
    targets = sys.argv[1:]
    if not targets:
        print("VALIDATION OK: no files passed")
        return
    for path in targets:
        if not os.path.isfile(path):
            fail(f"missing file {path}")
        check_schema(path)
        # Toman/rial: a note column that says toman must not sit next to a rial
        # value of the same magnitude without a x10. Checked loosely via the unit.
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                unit = (row.get("unit") or "").lower()
                notes = (row.get("notes") or "").lower()
                if "toman" in unit and "rial" in notes and "x10" not in notes:
                    fail(f"{path} toman unit without a stated x10 conversion")
    print("VALIDATION OK")


if __name__ == "__main__":
    main()
