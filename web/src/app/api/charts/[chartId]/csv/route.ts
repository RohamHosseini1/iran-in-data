import fs from "node:fs";
import path from "node:path";

import { getCatalog, getChartData } from "@/lib/data/catalog";

export const dynamic = "force-static";
export const dynamicParams = false;
export const revalidate = false;

export function generateStaticParams() {
  return getCatalog().map((e) => ({ chartId: e.chart_id }));
}

const DATA_ROOT = process.env.IRAN_DATA_ROOT ?? path.resolve(process.cwd(), "..");

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ chartId: string }> }
) {
  const { chartId: raw } = await params;
  let chartId = raw;
  try {
    chartId = decodeURIComponent(raw);
  } catch {}

  // Only serve files that exist in the catalog — no path traversal.
  const entry = getCatalog().find((e) => e.chart_id === chartId);
  if (!entry) return new Response("Not found", { status: 404 });

  // chart_id → on-disk folder: the materializer slugifies "/" (e.g. "Swine / pigs").
  const csv = fs.readFileSync(
    path.join(DATA_ROOT, "data", "charts", entry.chart_id.replace(/\//g, "_"), "data.csv"),
    "utf-8"
  );
  const extra = getChartData(entry.chart_id).filter((r) =>
    r.variant_code.includes("__US_CPI_REAL_2015") ||
    r.variant_code.includes("__IRR_CPI_REAL_2015")
  );
  const header = csv.slice(0, csv.indexOf("\n")).split(",");
  const esc = (value: string) =>
    /[",\n]/.test(value) ? `"${value.replace(/"/g, '""')}"` : value;
  const extraText = extra
    .map((r) => {
      const cells: Record<string, string> = {
        country_iso3: r.country_iso3,
        country_name: r.country_name,
        year: String(r.year),
        value: String(r.value),
        unit: r.unit,
        variant_code: r.variant_code,
        variant_label: r.variant_label,
        source_dataset: r.source_dataset,
        original_period_label: r.original_period_label ?? "",
      };
      return header.map((h) => esc(cells[h.trim()] ?? "")).join(",");
    })
    .join("\n");
  const body = extraText
    ? csv.replace(/\n?$/, "\n") + extraText + "\n"
    : csv;
  return new Response(body, {
    headers: {
      "content-type": "text/csv; charset=utf-8",
      "content-disposition": `attachment; filename="${entry.chart_id.replace(/[^\w.-]+/g, "_")}.csv"`,
      "cache-control": "public, max-age=3600, s-maxage=31536000",
    },
  });
}
