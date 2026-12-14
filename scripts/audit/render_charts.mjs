/**
 * Render each live chart the way web/src/app/[locale]/charts/[chartId]/page.tsx
 * does: echarts SVG SSR, 860x430, default variant, Iran only when Iran is in
 * the data. Reads JSONL from argv[2], writes JSONL of {id, ok, paths, bytes, error}.
 *
 * This is the chart in the initial HTML (web/src/lib/charts/ssr.ts), not the
 * page chrome around it.
 */
import { createRequire } from "node:module";
import fs from "node:fs";
import readline from "node:readline";

const require = createRequire(
  new URL("../../web/package.json", import.meta.url)
);
const echarts = require("echarts");

const input = process.argv[2];
const output = process.argv[3];
if (!input || !output) {
  console.error("usage: render_charts.mjs <in.jsonl> <out.jsonl>");
  process.exit(1);
}

const out = fs.createWriteStream(output);
let n = 0;

const rl = readline.createInterface({
  input: fs.createReadStream(input),
  crlfDelay: Infinity,
});

for await (const line of rl) {
  if (!line.trim()) continue;
  const job = JSON.parse(line);
  let record;
  try {
    const chart = echarts.init(null, null, {
      renderer: "svg",
      ssr: true,
      width: 860,
      height: 430,
    });
    const series = (job.series || []).map((s) => ({
      name: s.name,
      type: "line",
      data: s.points,
      connectNulls: true,
      showSymbol: false,
      smooth: job.time ? undefined : 0.35,
      smoothMonotone: job.time ? undefined : "x",
      sampling: job.time ? "lttb" : undefined,
    }));
    chart.setOption({
      animation: false,
      xAxis: job.time
        ? { type: "time", min: (v) => v.min, max: (v) => v.max }
        : { type: "value", min: (v) => v.min, max: (v) => v.max },
      yAxis: {
        type: "value",
        scale: false,
        min: job.zero ? 0 : undefined,
      },
      series,
    });
    const svg = chart.renderToSVGString();
    chart.dispose();
    const paths = (svg.match(/<path\b/g) || []).length;
    record = {
      id: job.id,
      ok: paths > 0 && svg.includes("d="),
      paths,
      bytes: svg.length,
      error: "",
    };
  } catch (err) {
    record = {
      id: job.id,
      ok: false,
      paths: 0,
      bytes: 0,
      error: String(err && err.message ? err.message : err),
    };
  }
  out.write(JSON.stringify(record) + "\n");
  n += 1;
  if (n % 200 === 0) console.error(`rendered ${n}`);
}
out.end();
await new Promise((resolve) => out.on("finish", resolve));
console.error(`rendered ${n} total`);
