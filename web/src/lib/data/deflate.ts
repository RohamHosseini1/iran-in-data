export const REAL_BASE_YEAR = 2015;

/** nominal_t * (index_base / index_t). Null when that year has no index. */
export function deflate(
  nominal: number,
  year: number,
  index: Record<string, number>,
  baseYear = REAL_BASE_YEAR
): number | null {
  const cpi = index[String(year)];
  const base = index[String(baseYear)];
  if (cpi == null || base == null || cpi === 0 || !Number.isFinite(nominal)) return null;
  return nominal * (base / cpi);
}

export type MoneyKind = "usd_nominal" | "usd_real" | "lcu_nominal" | "lcu_real" | null;

export function moneyKind(unit: string, label: string, code: string): MoneyKind {
  const blob = `${unit} ${label} ${code}`.toLowerCase();
  if (/%|percent|premium|index|change_pct|change_abs|\.zs$|\.zg$/.test(blob)) return null;
  const real = /constant|real 2015|computed_real|\.kd$|\.kn$|usd_real|irr_cpi_real|us_cpi_real/.test(blob);
  const usd = /us\$|usd|dollar|\.cd$|usd_nominal/.test(blob);
  const lcu = /rial|toman|\blcu\b|\birr\b|\.cn$|\.kn$/.test(blob);
  if (usd && !lcu) return real ? "usd_real" : "usd_nominal";
  if (lcu && !usd) return real ? "lcu_real" : "lcu_nominal";
  return null;
}
