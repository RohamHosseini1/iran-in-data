#!/usr/bin/env python3
"""Refresh FAOSTAT charts from the official bulk files.

The FAOSTAT data API was returning HTTP 521 when this collector was written.
The bulk normalized zips are the same publication. Item and element names are
matched to the chart id and the variant code. Units that do not match the
chart are skipped.
"""
from __future__ import annotations

import csv
import io
import os
import urllib.request
import zipfile

from collectors.update import apply_points, blank_summary, live_ids, print_summary, read_chart

CACHE = "/tmp/fao-bulk"
AREAS = {
    "Argentina": "ARG",
    "Spain": "ESP",
    "Iran (Islamic Republic of)": "IRN",
    "Iraq": "IRQ",
    "Italy": "ITA",
    "Republic of Korea": "KOR",
    "Russian Federation": "RUS",
    "Saudi Arabia": "SAU",
    "Türkiye": "TUR",
    "United States of America": "USA",
    "Venezuela (Bolivarian Republic of)": "VEN",
}
FILES = {
    "faostat-qcl": (
        "qcl.zip",
        "https://bulks-faostat.fao.org/production/Production_Crops_Livestock_E_All_Data_(Normalized).zip",
        "Production_Crops_Livestock_E_All_Data_(Normalized).csv",
    ),
    "faostat-pp": (
        "prices.zip",
        "https://bulks-faostat.fao.org/production/Prices_E_All_Data_(Normalized).zip",
        "Prices_E_All_Data_(Normalized).csv",
    ),
    "faostat-pa": (
        "prices.zip",
        "https://bulks-faostat.fao.org/production/Prices_E_All_Data_(Normalized).zip",
        "Prices_E_All_Data_(Normalized).csv",
    ),
    "faostat-fbs": (
        "fbs.zip",
        "https://bulks-faostat.fao.org/production/FoodBalanceSheets_E_All_Data_(Normalized).zip",
        "FoodBalanceSheets_E_All_Data_(Normalized).csv",
    ),
    "faostat-fbsh": (
        "fbsh.zip",
        "https://bulks-faostat.fao.org/production/FoodBalanceSheetsHistoric_E_All_Data_(Normalized).zip",
        "FoodBalanceSheetsHistoric_E_All_Data_(Normalized).csv",
    ),
}


def norm(text: str) -> str:
    return " ".join((text or "").lower().replace(",", " ").split())


def item_of(chart_id: str) -> str:
    body = chart_id[len("faostat__"):]
    return body.rsplit("__", 1)[0]


def download(name: str, url: str) -> str:
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, name)
    if os.path.isfile(path) and os.path.getsize(path) > 1000:
        return path
    request = urllib.request.Request(url, headers={"User-Agent": "iran-in-data"})
    with urllib.request.urlopen(request, timeout=180) as response, open(path, "wb") as handle:
        while True:
            chunk = response.read(1 << 20)
            if not chunk:
                break
            handle.write(chunk)
    return path


def load_domain(source: str, items: set[str]) -> dict[tuple, dict[str, tuple[str, str]]]:
    name, url, member = FILES[source]
    path = download(name, url)
    found: dict[tuple, dict[str, tuple[str, str]]] = {}
    with zipfile.ZipFile(path) as archive:
        names = archive.namelist()
        csv_name = member if member in names else next(n for n in names if n.endswith(".csv") and "Data" in n)
        with archive.open(csv_name) as raw:
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8", newline=""))
            for row in reader:
                iso = AREAS.get(row.get("Area") or "")
                item = norm(row.get("Item") or "")
                if iso is None or item not in items:
                    continue
                element = norm(row.get("Element") or "")
                year = (row.get("Year") or "")[:4]
                value = (row.get("Value") or "").strip()
                unit = (row.get("Unit") or "").strip()
                if not year.isdigit() or not value:
                    continue
                found.setdefault((iso, item, element), {})[year] = (unit, value)
    return found


def main() -> dict:
    summary = blank_summary("faostat")
    charts = live_ids("faostat__")
    summary["series_checked"] = len(charts)
    by_source: dict[str, set[str]] = {}
    plan = []
    for chart_id in charts:
        _, _, rows = read_chart(chart_id)
        item = norm(item_of(chart_id))
        variants = {}
        for row in rows:
            code = row.get("variant_code") or ""
            element = norm(code.split(":", 1)[-1])
            source = row.get("source_dataset") or ""
            if source not in FILES or not element:
                continue
            variants.setdefault((source, element), {})[row.get("country_iso3") or ""] = row
            by_source.setdefault(source, set()).add(item)
        plan.append((chart_id, item, variants))
    tables = {}
    for source, items in by_source.items():
        try:
            tables[source] = load_domain(source, items)
        except Exception as exc:
            summary["failures"].append(f"{source} download {type(exc).__name__}: {exc}")
            tables[source] = {}
    for chart_id, item, variants in plan:
        incoming = []
        matched = False
        for (source, element), templates in variants.items():
            table = tables.get(source) or {}
            if not table:
                continue
            for iso, template in templates.items():
                unit = (template.get("unit") or "").strip().lower()
                series = table.get((iso, item, element)) or {}
                if series:
                    matched = True
                for year, (fao_unit, value) in series.items():
                    if unit and fao_unit.strip().lower() != unit:
                        continue
                    row = dict(template)
                    row["year"] = year
                    row["value"] = value
                    incoming.append(row)
        if variants and not matched and all(tables.get(source) for source, _element in variants):
            summary["failures"].append(f"{chart_id} no matching FAO rows")
        if incoming:
            apply_points(chart_id, incoming, summary)
    print_summary(summary)
    return summary


if __name__ == "__main__":
    main()
