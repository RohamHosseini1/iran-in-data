#!/usr/bin/env python3
"""Refresh IMF WEO series already stored on the live WEO charts.

Uses the IMF DataMapper API. SDMX host dataservices.imf.org does not resolve
from this network. Each indicator is fetched once for every country.
"""
from __future__ import annotations

import json
import urllib.request

from collectors.update import apply_points, blank_summary, live_ids, print_summary, read_chart

API = "https://www.imf.org/external/datamapper/api/v1/{code}"


def fetch(code: str) -> tuple[str, dict | str]:
    request = urllib.request.Request(
        API.format(code=code),
        headers={"User-Agent": "Mozilla/5.0 (compatible; iran-in-data/1.0)", "Accept": "application/json"},
    )
    last = "no attempt"
    for _ in range(3):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                payload = json.loads(response.read().decode("utf-8"))
            break
        except Exception as exc:
            last = f"{type(exc).__name__}: {exc}"
            payload = None
    if payload is None:
        return code, last
    values = (payload.get("values") or {}).get(code)
    if not isinstance(values, dict):
        return code, "no values"
    return code, values


def main() -> dict:
    summary = blank_summary("weo")
    wanted: dict[str, list[str]] = {}
    for chart_id in live_ids("weo__"):
        _, _, rows = read_chart(chart_id)
        for row in rows:
            code = row.get("variant_code") or ""
            if code:
                wanted.setdefault(code, []).append(chart_id)
    summary["series_checked"] = len(wanted)
    for code, charts in wanted.items():
        _, result = fetch(code)
        if isinstance(result, str):
            summary["failures"].append(f"{code} {result}")
            continue
        for chart_id in set(charts):
            _, _, rows = read_chart(chart_id)
            templates = {}
            for row in rows:
                if row.get("variant_code") == code:
                    templates[row.get("country_iso3") or ""] = row
            incoming = []
            for iso, template in templates.items():
                series = result.get(iso)
                if not isinstance(series, dict):
                    continue
                for year, value in series.items():
                    if value in (None, "", "n/a"):
                        continue
                    row = dict(template)
                    row["year"] = str(year)[:4]
                    row["value"] = f"{float(value):.12g}"
                    incoming.append(row)
            if incoming:
                apply_points(chart_id, incoming, summary)
    print_summary(summary)
    return summary


if __name__ == "__main__":
    main()
