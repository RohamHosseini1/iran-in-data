export interface VariantRef {
  code: string;
  label: string;
  unit: string;
}

export interface MeasureGroup {
  key: string;
  variants: VariantRef[];
}

function baseName(v: VariantRef): string {
  return v.label
    .replace(/\s*\([^)]*\)\s*/g, " ")
    .replace(/\s+/g, " ")
    .trim()
    .toLowerCase();
}

function family(v: VariantRef): "percent" | "index" | "money" | "other" {
  const blob = `${v.unit} ${v.label} ${v.code}`.toLowerCase();
  if (/%|percent|premium|\.zs$|\.zg$|change_pct/.test(blob)) return "percent";
  if (/index|= ?100/.test(blob) && !/us\$|usd/.test(blob)) return "index";
  if (/us\$|usd|dollar|rial|toman|\blcu\b|\birr\b|constant|current/.test(blob))
    return "money";
  return "other";
}

function isOhlc(v: VariantRef): boolean {
  return /_(open|high|low|close)$/i.test(v.code);
}

/** One group is one measure. Currency versions of that measure stay in the group. */
export function measureGroups(variants: VariantRef[]): MeasureGroup[] {
  const map = new Map<string, VariantRef[]>();
  for (const v of variants) {
    const key = isOhlc(v) ? "ohlc|money" : `${baseName(v)}|${family(v) === "money" ? "money" : family(v) + "|" + (v.unit || "")}`;
    const list = map.get(key) ?? [];
    list.push(v);
    map.set(key, list);
  }
  return [...map.entries()].map(([key, list]) => ({ key, variants: list }));
}

export function groupOf(groups: MeasureGroup[], code: string): MeasureGroup | undefined {
  return groups.find((g) => g.variants.some((v) => v.code === code));
}

/**
 * The measure the page should open on. Production pages open on production.
 * Gold pages open on the close. A level beats a share when the title is not a share.
 */
export function pickPrimaryCode(variants: VariantRef[], title = ""): string {
  if (!variants.length) return "";
  const titleL = title.toLowerCase();
  const close = variants.find((v) => /_close$/i.test(v.code));
  if (close && variants.some((v) => /gold|coin|سکه|azadi|emami/i.test(`${v.code} ${v.label}`))) {
    return close.code;
  }
  if (/production/.test(titleL)) {
    const prod = variants.find(
      (v) => /^production$/i.test(v.label) || /:production$/i.test(v.code)
    );
    if (prod) return prod.code;
  }
  if (/\byield\b/.test(titleL)) {
    const y = variants.find((v) => /^yield$/i.test(v.label));
    if (y) return y.code;
  }
  const shareTitle = /percent|share|%/.test(titleL);
  if (shareTitle) {
    const zs = variants.find((v) => /\.ZS$/i.test(v.code));
    if (zs) return zs.code;
    const asPercent = variants.find(
      (v) => /_pct$/i.test(v.code) || /\bpercent\b/i.test(v.unit)
    );
    if (asPercent) return asPercent.code;
  }
  // A page titled GDP opens on constant-price GDP, not current dollars.
  const gdpTitle = /\bgdp\b/.test(titleL) || /gross domestic product/.test(titleL);
  if (gdpTitle && !/per capita|growth|deflator|share|%/.test(titleL)) {
    const real = variants.find(
      (v) =>
        /NY\.GDP\.MKTP\.KD$/i.test(v.code) ||
        (/constant 2015 US\$/i.test(`${v.unit} ${v.label}`) && /gdp/i.test(v.label))
    );
    if (real) return real.code;
  }
  if (/per capita/.test(titleL) && !/share|%/.test(titleL)) {
    const realCap = variants.find((v) => /\.KD$/i.test(v.code) && !/\.ZG$/i.test(v.code));
    if (realCap) return realCap.code;
  }
  const parallel = variants.find(
    (v) =>
      /parallel|black[\s_-]?market|بازار\s*آزاد/i.test(`${v.code} ${v.label}`) &&
      !/_(open|high|low)$|change_/i.test(v.code)
  );
  if (parallel) return parallel.code;
  if (!/percent|share|%/.test(titleL)) {
    const level = variants.find(
      (v) => !/%|percent|share of/i.test(`${v.unit} ${v.label}`)
    );
    const share = variants.find((v) => /%|percent|share of/i.test(`${v.unit} ${v.label}`));
    if (level && share) return level.code;
  }
  return variants[0].code;
}

export function headingUnit(v: VariantRef | undefined): string {
  if (!v) return "";
  const unit = (v.unit || "").trim();
  if (unit) return unit;
  const m = v.label.match(/\(([^)]+)\)\s*$/);
  return m ? m[1] : "";
}
