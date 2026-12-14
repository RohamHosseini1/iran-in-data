/** Crop year "2010/11" (the season that starts in 2010). Not a calendar month. */
export function cropYear(label: string | undefined): number | null {
  const m = (label ?? "").trim().match(/^(\d{4})\/(\d{2})$/);
  if (!m) return null;
  const year = Number(m[1]);
  const suffix = Number(m[2]);
  if (suffix === (year + 1) % 100) return year;
  return null;
}

export type Grain = "daily" | "weekly" | "monthly";
export type RangeKey = "1M" | "6M" | "1Y" | "5Y" | "all";

const DAY = 86400000;
const RANGE_MS: Record<Exclude<RangeKey, "all">, number> = {
  "1M": 31 * DAY,
  "6M": 183 * DAY,
  "1Y": 366 * DAY,
  "5Y": 366 * 5 * DAY,
};

/** Last observation in each week or month. Daily is unchanged. */
export function closeOfPeriod(
  times: number[],
  values: (number | null)[],
  grain: Grain
): { times: number[]; values: (number | null)[] } {
  if (grain === "daily") return { times, values };
  const buckets = new Map<string, { t: number; v: number }>();
  for (let i = 0; i < times.length; i++) {
    const v = values[i];
    if (v == null) continue;
    const d = new Date(times[i]);
    const key =
      grain === "monthly"
        ? `${d.getUTCFullYear()}-${d.getUTCMonth()}`
        : `W${Math.floor(times[i] / (7 * 86400000))}`;
    const prev = buckets.get(key);
    if (!prev || times[i] >= prev.t) buckets.set(key, { t: times[i], v });
  }
  const rows = [...buckets.values()].sort((a, b) => a.t - b.t);
  return { times: rows.map((r) => r.t), values: rows.map((r) => r.v) };
}

/** Shared time axis: range first, then close-of-period for every column. */
export function reshapeAligned(
  times: number[],
  columns: (number | null)[][],
  grain: Grain,
  range: RangeKey
): { times: number[]; columns: (number | null)[][] } {
  const ranged = applyRange(
    times,
    times.map(() => 1),
    range
  );
  const keep = new Set(ranged.times);
  const idx = times.map((t, i) => (keep.has(t) ? i : -1)).filter((i) => i >= 0);
  const slicedT = idx.map((i) => times[i]);
  const slicedC = columns.map((col) => idx.map((i) => col[i] ?? null));
  if (grain === "daily") return { times: slicedT, columns: slicedC };
  const buckets = new Map<string, number[]>();
  slicedT.forEach((t, i) => {
    const d = new Date(t);
    const key =
      grain === "monthly"
        ? `${d.getUTCFullYear()}-${d.getUTCMonth()}`
        : `W${Math.floor(t / (7 * 86400000))}`;
    const list = buckets.get(key) ?? [];
    list.push(i);
    buckets.set(key, list);
  });
  const groups = [...buckets.values()].sort((a, b) => slicedT[a[0]] - slicedT[b[0]]);
  return {
    times: groups.map((g) => slicedT[g[g.length - 1]]),
    columns: slicedC.map((col) =>
      groups.map((g) => {
        for (let k = g.length - 1; k >= 0; k--) {
          const v = col[g[k]];
          if (v != null) return v;
        }
        return null;
      })
    ),
  };
}

export function applyRange(
  times: number[],
  values: (number | null)[],
  range: RangeKey
): { times: number[]; values: (number | null)[] } {
  if (range === "all" || times.length === 0) return { times, values };
  const end = times[times.length - 1];
  const start = end - RANGE_MS[range];
  const nextT: number[] = [];
  const nextV: (number | null)[] = [];
  for (let i = 0; i < times.length; i++) {
    if (times[i] >= start) {
      nextT.push(times[i]);
      nextV.push(values[i]);
    }
  }
  return { times: nextT, values: nextV };
}
