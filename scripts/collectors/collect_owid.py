#!/usr/bin/env python3
"""Refresh Our World in Data grapher CSVs for the live OWID charts.

The grapher slug is the variant code, or the part before __ when the code
also carries a column name. The numeric column that agrees with the stored
Iran series is the one that gets updated.
"""
from __future__ import annotations

import csv
import io
import urllib.request

from collectors.update import apply_points, blank_summary, live_ids, print_summary, read_chart

URL = "https://ourworldindata.org/grapher/{slug}.csv"


def slug_of(code: str) -> str:
    return code.split("__", 1)[0]


def fetch(slug: str) -> tuple[str, list[dict] | str]:
    request = urllib.request.Request(URL.format(slug=slug), headers={"User-Agent": "iran-in-data"})
    try:
        with urllib.request.urlopen(request, timeout=90) as response:
            text = response.read().decode("utf-8")
    except Exception as exc:
        return slug, f"{type(exc).__name__}: {exc}"
    return slug, list(csv.DictReader(io.StringIO(text)))


def value_column(rows: list[dict], existing: dict[tuple[str, str], str]) -> str | None:
    if not rows:
        return None
    skip = {"Entity", "Code", "Year", "entity", "code", "year"}
    columns = [name for name in rows[0] if name not in skip]
    best, best_hits = None, -1
    for column in columns:
        hits = 0
        numeric = 0
        for row in rows:
            if row.get("Code") != "IRN":
                continue
            raw = (row.get(column) or "").strip()
            if not raw:
                continue
            try:
                float(raw)
            except ValueError:
                continue
            numeric += 1
            stored = existing.get(("IRN", row.get("Year") or ""))
            if stored is not None:
                try:
                    if abs(float(stored) - float(raw)) / max(abs(float(stored)), 1e-12) < 0.02:
                        hits += 1
                except ValueError:
                    pass
        if numeric and hits > best_hits:
            best, best_hits = column, hits
    return best


def main() -> dict:
    summary = blank_summary("owid")
    charts = live_ids("owid__")
    summary["series_checked"] = len(charts)
    for chart_id in charts:
        _, _, rows = read_chart(chart_id)
        codes = {}
        for row in rows:
            code = row.get("variant_code") or ""
            if code:
                codes.setdefault(code, {})[(row.get("country_iso3") or "", row.get("year") or "")] = row.get("value") or ""
        for code, existing in codes.items():
            slug = slug_of(code)
            _, table = fetch(slug)
            if isinstance(table, str):
                summary["failures"].append(f"{chart_id} {slug} {table}")
                continue
            column = value_column(table, existing)
            if not column:
                summary["failures"].append(f"{chart_id} {slug} no matching column")
                continue
            templates = {}
            for row in rows:
                if row.get("variant_code") == code:
                    templates[row.get("country_iso3") or ""] = row
            incoming = []
            for record in table:
                iso = record.get("Code") or ""
                template = templates.get(iso)
                if template is None or not (record.get(column) or "").strip():
                    continue
                try:
                    value = f"{float(record[column]):.12g}"
                except ValueError:
                    continue
                row = dict(template)
                row["year"] = (record.get("Year") or "")[:4]
                row["value"] = value
                incoming.append(row)
            if incoming:
                apply_points(chart_id, incoming, summary)
    print_summary(summary)
    return summary


if __name__ == "__main__":
    main()
