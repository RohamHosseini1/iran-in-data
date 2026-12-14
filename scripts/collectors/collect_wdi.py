#!/usr/bin/env python3
"""Refresh World Bank indicator codes already stored on live WDI charts.

Uses the World Bank API v2. Only countries already on each chart are kept.
Computed real-series codes are left to the site's own deflator.
"""
from __future__ import annotations

import json
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

from collectors.update import apply_points, blank_summary, live_ids, print_summary, read_chart

COUNTRIES = "ARG;ESP;IRN;IRQ;ITA;KOR;RUS;SAU;TUR;USA;VEN"
API = "https://api.worldbank.org/v2/country/" + COUNTRIES + "/indicator/{code}"


def is_source_code(code: str) -> bool:
    if not code or "COMPUTED" in code or code.endswith(("__US_CPI_REAL_2015", "__IRR_CPI_REAL_2015")):
        return False
    return "." in code and code.replace(".", "").replace("_", "").isalnum()


def fetch(code: str) -> tuple[str, list[dict] | str]:
    url = API.format(code=urllib.parse.quote(code, safe=".")) + "?format=json&per_page=20000"
    request = urllib.request.Request(url, headers={"User-Agent": "iran-in-data"})
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            payload = json.loads(response.read().decode("utf-8"))
    except Exception as exc:
        return code, f"{type(exc).__name__}: {exc}"
    if not isinstance(payload, list) or len(payload) < 2 or not isinstance(payload[1], list):
        message = payload[0].get("message") if isinstance(payload, list) and payload else payload
        return code, f"no data: {message}"
    points = []
    for obs in payload[1]:
        if not isinstance(obs, dict) or obs.get("value") is None:
            continue
        iso = (obs.get("countryiso3code") or "").strip()
        year = str(obs.get("date") or "").strip()
        if iso and year[:4].isdigit():
            points.append((iso, year[:4], obs["value"]))
    return code, points


def main() -> dict:
    summary = blank_summary("wdi")
    wanted: dict[str, list[str]] = {}
    for chart_id in live_ids("wdi__"):
        _, _, rows = read_chart(chart_id)
        for row in rows:
            code = row.get("variant_code") or ""
            if is_source_code(code):
                wanted.setdefault(code, []).append(chart_id)
    summary["series_checked"] = len(wanted)
    fetched: dict[str, list | str] = {}
    with ThreadPoolExecutor(max_workers=12) as pool:
        futures = [pool.submit(fetch, code) for code in wanted]
        for future in as_completed(futures):
            code, result = future.result()
            fetched[code] = result
    by_chart: dict[str, list[dict]] = {}
    for code, charts in wanted.items():
        result = fetched.get(code)
        if isinstance(result, str):
            summary["failures"].append(f"{code} {result}")
            continue
        by_iso_year = {(iso, year): value for iso, year, value in result}
        for chart_id in set(charts):
            _, _, rows = read_chart(chart_id)
            templates = {}
            for row in rows:
                if row.get("variant_code") == code:
                    templates[row.get("country_iso3") or ""] = row
            bucket = by_chart.setdefault(chart_id, [])
            for iso, template in templates.items():
                for (point_iso, year), value in by_iso_year.items():
                    if point_iso != iso:
                        continue
                    row = dict(template)
                    row["year"] = year
                    row["value"] = f"{float(value):.12g}"
                    bucket.append(row)
    for chart_id, incoming in by_chart.items():
        if incoming:
            apply_points(chart_id, incoming, summary)
    print_summary(summary)
    return summary


if __name__ == "__main__":
    main()
