#!/usr/bin/env python3
"""Run the source collectors. Quarterly: WDI and WEO. Annual: FAOSTAT, OWID, WID."""
from __future__ import annotations

import argparse
import sys

from collectors.collect_faostat import main as faostat
from collectors.collect_owid import main as owid
from collectors.collect_weo import main as weo
from collectors.collect_wdi import main as wdi
from collectors.collect_wid import main as wid

GROUPS = {
    "quarterly": [("wdi", wdi), ("weo", weo)],
    "annual": [("faostat", faostat), ("owid", owid), ("wid", wid)],
}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--group", choices=["quarterly", "annual", "all"], default="all")
    args = parser.parse_args()
    names = []
    if args.group in ("quarterly", "all"):
        names.extend(GROUPS["quarterly"])
    if args.group in ("annual", "all"):
        names.extend(GROUPS["annual"])
    failures = 0
    for name, fn in names:
        print(f"=== {name} ===")
        try:
            summary = fn()
        except Exception as exc:
            print(f"{name}: FAILED {type(exc).__name__}: {exc}")
            failures += 1
            continue
        if summary["failures"]:
            print(f"{name}: {len(summary['failures'])} failures listed above")
    return 0


if __name__ == "__main__":
    sys.exit(main())
