#!/usr/bin/env python3
"""Refresh World Inequality Database series already on the live WID charts.

The public API is api.wid.world. A 403 is reported as a failure for that
series. Nothing is invented when the API refuses the request.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request

from collectors.update import apply_points, blank_summary, live_ids, print_summary, read_chart

ISO2 = {
    "ESP": "ES", "IRN": "IR", "KOR": "KR", "RUS": "RU", "SAU": "SA",
    "SUN": "SU", "TUR": "TR", "USA": "US", "VEN": "VE",
}


def fetch(variable: str, iso2: str) -> list | str:
    query = urllib.parse.urlencode({"variable": variable, "country": iso2, "year": "1990-2025"})
    url = "https://api.wid.world/data?" + query
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; iran-in-data/1.0)",
            "Accept": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"
    if isinstance(payload, dict) and payload.get("message"):
        return str(payload["message"])
    if not isinstance(payload, list):
        return "unexpected payload"
    return payload


def year_value(record: dict) -> tuple[str, str] | None:
    year = str(record.get("year") or record.get("percentile") or "")[:4]
    value = record.get("value")
    if value is None:
        value = record.get("data")
    if not year.isdigit() or value in (None, ""):
        return None
    try:
        return year, f"{float(value):.12g}"
    except (TypeError, ValueError):
        return None


def main() -> dict:
    summary = blank_summary("wid")
    charts = live_ids("wid__")
    variables = set()
    for chart_id in charts:
        _, _, rows = read_chart(chart_id)
        for row in rows:
            if row.get("variant_code"):
                variables.add(row["variant_code"])
    summary["series_checked"] = len(variables)
    cache: dict[tuple[str, str], list | str] = {}
    for chart_id in charts:
        _, _, rows = read_chart(chart_id)
        templates = {}
        for row in rows:
            code = row.get("variant_code") or ""
            iso = row.get("country_iso3") or ""
            if code and iso:
                templates[(code, iso)] = row
        incoming = []
        failed = set()
        for (code, iso), template in templates.items():
            iso2 = ISO2.get(iso)
            if not iso2:
                summary["failures"].append(f"{chart_id} {code} no WID code for {iso}")
                continue
            cached = cache.get((code, iso2))
            if cached is None:
                cached = fetch(code, iso2)
                cache[(code, iso2)] = cached
            if isinstance(cached, str):
                if (code, iso2) not in failed:
                    summary["failures"].append(f"{code} {iso2} {cached}")
                    failed.add((code, iso2))
                continue
            for record in cached:
                parsed = year_value(record)
                if not parsed:
                    continue
                year, value = parsed
                row = dict(template)
                row["year"] = year
                row["value"] = value
                incoming.append(row)
        if incoming:
            apply_points(chart_id, incoming, summary)
    print_summary(summary)
    return summary


if __name__ == "__main__":
    main()
