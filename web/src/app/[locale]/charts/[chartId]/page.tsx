import type { Metadata } from "next";
import Link from "@/components/link";
import { notFound } from "next/navigation";

import { getCatalog, getChartData, getChartEntry, getChartMeta } from "@/lib/data/catalog";
import { getChartEvents } from "@/lib/data/events";
import { getChartLaws } from "@/lib/data/annotations";
import { friendlyVariantLabel, pickDefaultVariant } from "@/lib/charts/variant-labels";
import { headingUnit, measureGroups } from "@/lib/charts/modality";
import { citationPublishers, citationText, pageSources, sourceWords } from "@/lib/charts/source-label";
import { axisUnit, labelUnitText } from "@/lib/charts/unit-format";
import { toPersianDigits } from "@/lib/calendar";
import { buildChartPayload } from "@/lib/data/payload";
import { buildLineOption } from "@/lib/charts/line-option";
import { renderChartSvg } from "@/lib/charts/ssr";
import { LIGHT_CHROME } from "@/lib/charts/palette";
import { isLocale, locales, type Locale } from "@/lib/i18n/config";
import { ChartExplorer } from "@/components/charts/chart-explorer";
import { ChartStateProvider } from "@/components/charts/chart-state";
import { LatestReading } from "@/components/charts/latest-reading";
import { Badge } from "@/components/ui/badge";

export function generateStaticParams() {
  const ids = getCatalog().map((e) => e.chart_id);
  return locales.flatMap((locale) =>
    ids.map((chartId) => ({ locale, chartId }))
  );
}

export const dynamic = "force-static";
export const dynamicParams = false;
export const revalidate = false;

interface PageProps {
  params: Promise<{ locale: string; chartId: string }>;
}

function resolveChartId(raw: string): string {
  try {
    return decodeURIComponent(raw);
  } catch {
    return raw;
  }
}

export async function generateMetadata({ params }: PageProps): Promise<Metadata> {
  const { locale, chartId } = await params;
  const entry = getChartEntry(resolveChartId(chartId));
  if (!entry || !isLocale(locale)) return {};
  const title = locale === "fa" ? entry.title_fa : entry.title;
  return {
    title,
    description: (locale === "fa" ? entry.description_fa : entry.description) || entry.description || undefined,
    alternates: {
      languages: Object.fromEntries(
        locales.map((l) => [l, `/${l}/charts/${encodeURIComponent(entry.chart_id)}`])
      ),
    },
  };
}

const STRINGS = {
  en: {
    charts: "Charts",
    download: "Download CSV",
    latestReading: "Latest reading",
    seriesMeta: "Series details",
    citations: "Citations",
    related: "Related charts",
    source: "Source",
    years: "Years",
    countries: "Countries",
    observations: "Observations",
    category: "Category",
    accessed: "Accessed",
    vsPrevYear: "vs. prior year",
    iranSeries: "IRN",
  },
  fa: {
    charts: "نمودارها",
    download: "دریافت CSV",
    latestReading: "آخرین مقدار",
    seriesMeta: "مشخصات سری",
    citations: "منابع",
    related: "نمودارهای مرتبط",
    source: "منبع",
    years: "بازه سال‌ها",
    countries: "کشورها",
    observations: "تعداد مشاهدات",
    category: "دسته",
    accessed: "تاریخ دسترسی",
    vsPrevYear: "نسبت به سال قبل",
    iranSeries: "ایران",
  },
};

export default async function ChartDetailPage({ params }: PageProps) {
  const { locale: rawLocale, chartId: rawChartId } = await params;
  if (!isLocale(rawLocale)) notFound();
  const locale = rawLocale as Locale;
  const chartId = resolveChartId(rawChartId);

  const entry = getChartEntry(chartId);
  if (!entry) notFound();

  const rows = getChartData(chartId);
  const payload = buildChartPayload(rows);
  const t = STRINGS[locale];
  const fa = locale === "fa";
  const title = fa ? entry.title_fa : entry.title;
  const category = fa ? entry.category_fa : entry.category;
  const yearDigits = (v: string | number) => (fa ? toPersianDigits(v) : String(v));
  // Some catalog rows carry a null/short year_range (a known data bug);
  // render an empty range instead of crashing the page.
  const yearRangeText = (range: unknown): string => {
    if (!Array.isArray(range) || range.length < 2) return "";
    return `${yearDigits(range[0])}–${yearDigits(range[1])}`;
  };

  // Initial view: default measure (black-market rate wins for FX charts),
  // Iran only (comparators are opt-in).
  const defaultVariant = pickDefaultVariant(payload.variants, entry.title);
  const groups = measureGroups(payload.variants);
  const primaryGroup =
    groups.find((g) => g.variants.some((v) => v.code === defaultVariant)) ??
    groups[0];
  const hasIran = payload.countries.some((c) => c.iso === "IRN");
  const iranOnly = entry.countries.length === 1 && entry.countries[0] === "IRN";
  const secondary = groups
    .filter((g) => g !== primaryGroup)
    .slice(0, 4)
    .map((g) => {
      const v = g.variants[0];
      const label = friendlyVariantLabel(v.label, locale, { iranOnly, code: v.code });
      const unit = axisUnit(headingUnit(v), iranOnly, fa) || "";
      const svg = renderChartSvg(
        buildLineOption({
          payload,
          variantCode: v.code,
          countries: hasIran ? ["IRN"] : payload.countries.map((c) => c.iso),
          chrome: LIGHT_CHROME,
          animate: false,
          unit: unit || undefined,
        }),
        { width: 420, height: 180 }
      );
      return { code: v.code, label, unit, svg };
    });
  const defaultVariantEntry = payload.variants.find(
    (v) => v.code === defaultVariant
  );
  const initialCountries = hasIran
    ? ["IRN"]
    : payload.countries.map((c) => c.iso);
  const ssrSvg = renderChartSvg(
    buildLineOption({
      payload,
      variantCode: defaultVariant,
      countries: initialCountries,
      chrome: LIGHT_CHROME,
      animate: false,
      unit: axisUnit(
        defaultVariantEntry?.unit || labelUnitText(defaultVariantEntry?.label),
        iranOnly,
        fa
      ),
      subYear: payload.subYear,
    }),
    { width: 860, height: 430 }
  );

  const events = getChartEvents(chartId);
  const laws = getChartLaws(chartId);

  const related = getCatalog()
    .filter((e) => e.category === entry.category && e.chart_id !== entry.chart_id)
    .slice(0, 6);

  const pageUrl = `https://iranindata.org/${locale}/charts/${encodeURIComponent(entry.chart_id)}`;
  let dateModified: string | undefined;
  try {
    const meta = getChartMeta(chartId) as { last_updated?: string; source?: string };
    const raw = meta.last_updated ?? "";
    const year = raw.match(/^((?:19|20)\d{2})/);
    if (year) {
      dateModified = /^\d{4}-\d{2}-\d{2}/.test(raw)
        ? raw.slice(0, 10)
        : /^\d{4}\/\d{2}\/\d{2}$/.test(raw)
          ? raw.replace(/\//g, "-")
          : `${year[1]}-07-01`;
    }
  } catch {
    dateModified = undefined;
  }
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Dataset",
    name: fa ? entry.title_fa || entry.title : entry.title,
    alternateName: fa ? entry.title : entry.title_fa || undefined,
    description: (fa ? entry.description_fa : entry.description) || entry.description || entry.title,
    dateModified,
    url: pageUrl,
    creator: [
      { "@type": "Person", name: "Roham Hosseini", url: "https://rohamhosseini.com" },
      ...(entry.citations?.[0]?.source_org
        ? [{ "@type": "Organization", name: entry.citations[0].source_org }]
        : []),
    ],
    license: "https://creativecommons.org/licenses/by/4.0/",
    isAccessibleForFree: true,
    temporalCoverage:
      Array.isArray(entry.year_range) && entry.year_range.length >= 2
        ? `${entry.year_range[0]}/${entry.year_range[1]}`
        : undefined,
    spatialCoverage: entry.countries.join(", "),
    variableMeasured: payload.variants.map((v) => ({
      "@type": "PropertyValue",
      name: v.label,
      unitText: v.unit || undefined,
    })),
    distribution: [
      {
        "@type": "DataDownload",
        encodingFormat: "text/csv",
        contentUrl: `https://iranindata.org/api/charts/${encodeURIComponent(entry.chart_id)}/csv`,
      },
    ],
    citation: entry.citations?.map((c) => c.source_org).filter(Boolean),
  };

  return (
    <div className="mx-auto min-w-0 max-w-6xl px-4 py-8 sm:px-6">
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      {/* Header block */}
      <nav className="data-label flex flex-wrap items-center gap-2">
        <Link href={`/${locale}/charts`} className="hover:text-foreground">
          {t.charts}
        </Link>
        <span aria-hidden>/</span>
        <span className="text-foreground/70">{category}</span>
      </nav>

      <div className="mt-4 flex flex-wrap items-start justify-between gap-4">
        <div className="min-w-0 max-w-3xl">
          <div className="flex flex-wrap items-center gap-3">
            <span className="font-data border border-border/80 px-2 py-0.5 text-[11px] text-foreground/80">
              {title}
            </span>
            {yearRangeText(entry.year_range) ? (
              <Badge variant="outline" className="rounded-full font-data text-[10px]">
                {yearRangeText(entry.year_range)}
              </Badge>
            ) : null}
            <a
              href={`/api/charts/${encodeURIComponent(entry.chart_id)}/csv`}
              download={`${entry.chart_id}.csv`}
              className="data-label border border-border/80 px-2 py-1 transition-colors hover:border-foreground/40 hover:text-foreground"
            >
              ↓ {t.download}
            </a>
          </div>
          <h1 className="mt-3 break-words text-2xl font-semibold tracking-tight sm:text-3xl">
            {title}
          </h1>
          {(fa ? entry.description_fa : entry.description) ? (
            <p className="mt-3 max-w-prose break-words text-sm leading-relaxed text-muted-foreground">
              {fa ? entry.description_fa : entry.description}
            </p>
          ) : null}
        </div>
      </div>

      {/* Rail + visualizer, sharing the selected-measure state so the
          latest reading always describes what the chart is showing. */}
      <ChartStateProvider initialVariant={defaultVariant}>
      <div className="mt-8 grid min-w-0 gap-6 lg:grid-cols-[272px_minmax(0,1fr)]">
        <aside className="flex flex-col gap-4">
          <LatestReading payload={payload} locale={locale} measureFallback={title} />

          <section
            className="rise-in border border-border/60 bg-card/40 p-4"
            data-technical="metadata"
            style={{ animationDelay: "90ms" }}
          >
            <h2 className="data-label">{t.seriesMeta}</h2>
            <dl className="mt-3 space-y-2 text-xs">
              <MetaRow
                label={t.source}
                value={
                  citationPublishers(
                    (entry.citations || []).map((c) => c.source_org),
                    fa
                  ) ||
                  pageSources(rows.map((r) => r.source_dataset), fa) ||
                  sourceWords(entry.primary_source || "", fa)
                }
              />
              <MetaRow label={t.years} value={yearRangeText(entry.year_range)} mono />
              <MetaRow label={t.countries} value={String(entry.countries.length)} mono />
              <MetaRow label={t.observations} value={entry.row_count.toLocaleString("en-US")} mono />
              <MetaRow label={t.category} value={category} />
            </dl>
          </section>

          {entry.citations?.length ? (
            <section
              className="rise-in border border-border/60 bg-card/40 p-4"
              data-technical="metadata"
              style={{ animationDelay: "180ms" }}
            >
              <h2 className="data-label">{t.citations}</h2>
              <ul className="mt-3 space-y-3">
                {entry.citations.map((c, i) => (
                  <li key={i} className="text-xs leading-relaxed">
                    <span className="text-foreground/90">{citationText(c.source_org, fa)}</span>
                    {c.source_url ? (
                      <>
                        {", "}
                        <a
                          href={c.source_url.split(" ; ")[0]}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="break-all text-muted-foreground underline decoration-border underline-offset-2 hover:text-foreground"
                        >
                          {shortUrl(c.source_url)}
                        </a>
                      </>
                    ) : null}
                    {c.access_date ? (
                      <div className="data-label mt-1">
                        {t.accessed}: {c.access_date}
                      </div>
                    ) : null}
                  </li>
                ))}
              </ul>
            </section>
          ) : null}
        </aside>

        <div className="rise-in min-w-0 max-w-full" style={{ animationDelay: "60ms" }}>
          <ChartExplorer
            payload={payload}
            locale={locale}
            ssrSvg={ssrSvg}
            events={events}
            laws={laws}
            secondary={secondary}
            primaryCode={defaultVariant}
          />
          <section className="mt-4 border border-border/60 p-4">
            <h2 className="data-label">{fa ? "روش" : "Method"}</h2>
            <p className="mt-2 text-sm leading-relaxed text-muted-foreground">
              {fa
                ? "ارقام اسمی همان رقمی است که منبع منتشر کرده. دلار ثابت ۲۰۱۵ بانک جهانی یعنی قیمت محلی، سپس نرخ ارز سال ۲۰۱۵. دلار تعدیل‌شده با تورم آمریکا یعنی دلار اسمی ضربدر شاخص قیمت مصرف‌کننده آمریکا در ۲۰۱۵ تقسیم بر همان شاخص در سال مشاهده. ریال تعدیل‌شده با تورم ایران از شاخص قیمت مصرف‌کننده ایران با پایه ۲۰۱۵ است. واحد هر نمودار در عنوان همان نمودار آمده است."
                : "Nominal figures are the ones the source published. Constant 2015 US dollars (World Bank) means local prices, then the 2015 exchange rate. US dollars adjusted for US inflation means the nominal dollar amount times the 2015 US consumer price index divided by that year's index (US Bureau of Labor Statistics, annual average). Rial and toman series adjusted for Iranian inflation use the Iranian consumer price index, base 2015. Each chart heading states its unit."}
            </p>
          </section>
          {payload.variants.length > 0 ? (
            <div className="mt-4 min-w-0 max-w-full overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="data-label text-left">
                  <th className="py-1">{fa ? "سنجه" : "Measure"}</th>
                  <th>{fa ? "واحد" : "Unit"}</th>
                  <th>{fa ? "آخرین" : "Latest"}</th>
                </tr>
              </thead>
              <tbody>
                {payload.variants.slice(0, 12).map((v) => {
                  const series = payload.values[v.code]?.IRN ?? payload.values[v.code]?.[payload.countries[0]?.iso ?? ""];
                  let latest = "";
                  if (series) {
                    for (let i = series.length - 1; i >= 0; i--) {
                      if (series[i] != null) {
                        latest = `${payload.years[i]}: ${series[i]}`;
                        break;
                      }
                    }
                  }
                  return (
                    <tr key={v.code} className="border-t border-border/50">
                      <td className="py-1 pr-3">{friendlyVariantLabel(v.label, locale, { iranOnly, code: v.code })}</td>
                      <td className="pr-3">{axisUnit(v.unit, iranOnly, fa) || ""}</td>
                      <td className="font-data">{latest}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
            </div>
          ) : null}
        </div>
      </div>
      </ChartStateProvider>

      {/* Related */}
      {related.length ? (
        <section className="mt-10">
          <h2 className="data-label">{t.related}</h2>
          <ul className="mt-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {related.map((e, i) => (
              <li
                key={e.chart_id}
                className="rise-in"
                style={{ animationDelay: `${250 + i * 60}ms` }}
              >
                <Link
                  href={`/${locale}/charts/${encodeURIComponent(e.chart_id)}`}
                  className="block border border-border/60 bg-card/40 px-4 py-3 text-sm transition-colors hover:border-foreground/30 hover:bg-muted/40"
                >
                  <span className="line-clamp-2">
                    {locale === "fa" ? e.title_fa : e.title}
                  </span>
                  <span className="data-label mt-1 block">
                    {yearRangeText(e.year_range)}
                  </span>
                </Link>
              </li>
            ))}
          </ul>
        </section>
      ) : null}
    </div>
  );
}

function MetaRow({
  label,
  value,
  mono,
}: {
  label: string;
  value: string;
  mono?: boolean;
}) {
  return (
    <div className="flex items-baseline justify-between gap-3">
      <dt className="data-label shrink-0">{label}</dt>
      <dd className={`text-end ${mono ? "font-data" : ""}`}>{value}</dd>
    </div>
  );
}

function shortUrl(url: string): string {
  const first = url.split(" ; ")[0];
  try {
    const u = new URL(first);
    return u.hostname.replace(/^www\./, "");
  } catch {
    return first.slice(0, 40);
  }
}
