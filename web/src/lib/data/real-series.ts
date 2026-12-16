import "server-only";

import fs from "node:fs";
import path from "node:path";

import type { DataRow } from "./types";
import { REAL_BASE_YEAR, deflate, moneyKind } from "./deflate";

interface DeflatorFile {
  us_cpi_u: { index: Record<string, number> };
  iran_cpi: { index: Record<string, number> };
}

let cached: DeflatorFile | null = null;

function deflators(): DeflatorFile | null {
  if (cached) return cached;
  const root = process.env.IRAN_DATA_ROOT ?? path.resolve(process.cwd(), "..");
  const file = path.join(root, "data/processed/deflators_annual.json");
  if (!fs.existsSync(file)) return null;
  cached = JSON.parse(fs.readFileSync(file, "utf-8")) as DeflatorFile;
  return cached;
}

const US_CODE = "__US_CPI_REAL_2015";
const IR_CODE = "__IRR_CPI_REAL_2015";

/**
 * Append inflation-adjusted rows. Nominal rows are not changed.
 * US dollar series use BLS CPI-U. Iranian rial and toman series use Iran's CPI.
 * Both are base 2015. Years with no index are left nominal only.
 */
export function appendRealSeries(rows: DataRow[]): DataRow[] {
  const table = deflators();
  if (!table || rows.length === 0) return rows;
  const codes = new Set(rows.map((r) => r.variant_code));
  const extra: DataRow[] = [];
  const seenNominalUsd = new Set<string>();
  const seenNominalLcu = new Set<string>();

  for (const row of rows) {
    const kind = moneyKind(row.unit, row.variant_label, row.variant_code);
    if (kind === "usd_nominal" && !seenNominalUsd.has(row.variant_code)) {
      seenNominalUsd.add(row.variant_code);
    }
    if (kind === "lcu_nominal" && !seenNominalLcu.has(row.variant_code)) {
      seenNominalLcu.add(row.variant_code);
    }
  }

  const hasRealLcu = [...codes].some(
    (c) => moneyKind("", c, c) === "lcu_real" || c.includes(IR_CODE)
  );

  const hasSnaReal = [...codes].some(
    (c) => /\.KD$/i.test(c) || /constant 2015 US\$/i.test(c)
  );
  // A World Bank constant-price series is already real GDP. Do not add a
  // second dollar series deflated by the US consumer price index.
  if (!hasSnaReal) {
  for (const code of seenNominalUsd) {
    const next = code + US_CODE;
    if (codes.has(next)) continue;
    for (const row of rows) {
      if (row.variant_code !== code) continue;
      const value = deflate(row.value, row.year, table.us_cpi_u.index, REAL_BASE_YEAR);
      if (value == null) continue;
      extra.push({
        ...row,
        value,
        variant_code: next,
        variant_label: "US$ adjusted with US CPI-U, base 2015",
        unit: "constant 2015 US$ (BLS CPI-U)",
      });
    }
  }
  }

  if (!hasRealLcu) {
    for (const code of seenNominalLcu) {
      const next = code + IR_CODE;
      if (codes.has(next)) continue;
      for (const row of rows) {
        if (row.variant_code !== code || row.country_iso3 !== "IRN") continue;
        const value = deflate(row.value, row.year, table.iran_cpi.index, REAL_BASE_YEAR);
        if (value == null) continue;
        const toman = /toman/i.test(`${row.unit} ${row.variant_label}`);
        extra.push({
          ...row,
          value,
          variant_code: next,
          variant_label: toman
            ? "toman adjusted with Iran CPI, base 2015"
            : "rial adjusted with Iran CPI, base 2015",
          unit: toman
            ? "constant 2015 toman (Iran CPI)"
            : "constant 2015 rial (Iran CPI)",
        });
      }
    }
  }

  return extra.length ? rows.concat(extra) : rows;
}
