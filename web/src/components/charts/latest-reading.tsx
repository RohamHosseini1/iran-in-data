"use client";

import * as React from "react";

import { useChartVariant } from "./chart-state";
import { friendlyVariantLabel, pickDefaultVariant } from "@/lib/charts/variant-labels";
import { unitFromLabel, unitInline } from "@/lib/charts/unit-format";
import { toPersianDigits } from "@/lib/calendar";
import type { ChartPayload } from "@/lib/data/payload";
import type { Locale } from "@/lib/i18n/config";
import { CountUp } from "@/components/delight/count-up";

const STRINGS = {
  en: {
    latestReading: "Latest reading",
    vsPrevYear: "vs. prior year",
    vsPrev: "vs. prior reading",
    vsYear: "vs.",
    iranSeries: "Iran",
  },
  fa: {
    latestReading: "آخرین مقدار",
    vsPrevYear: "نسبت به سال قبل",
    vsPrev: "نسبت به مقدار قبلی",
    vsYear: "نسبت به",
    iranSeries: "ایران",
  },
};

interface Latest {
  /** Display label for when the reading is from: year or period label. */
  when: string;
  value: number;
  delta: number | null;
  /** True when the series is already a percent, so the badge is percentage points. */
  points: boolean;
  /** Earlier year, when the gap is not one calendar year. */
  versus: string | null;
  /** Compound annual growth from the first observation to the latest. */
  cagr: number | null;
  cagrYears: number | null;
  subYear: boolean;
}

function isRateSeries(code: string, unit: string, label: string): boolean {
  const blob = `${unit} ${label}`.toLowerCase();
  if (/\.ZG$|\.ZS$/i.test(code)) return true;
  return /%|percent|share of|premium|percentage/.test(blob);
}

/**
 * Iran's most recent value for the CURRENTLY SELECTED measure (shared state
 * with the visualizer). Number and unit render inline at the same size:
 * "42.1%", "2.5B USD", «۲٫۵ میلیارد دلار آمریکا». Sub-year series surface
 * their true latest observation (e.g. the latest daily FX print), not the
 * annual collapse.
 */
export function LatestReading({
  payload,
  locale,
  measureFallback,
}: {
  payload: ChartPayload;
  locale: Locale;
  /** Localized chart title: shown as the measure when the chart has a single
      variant (the raw dataset label would just repeat the title in English). */
  measureFallback?: string;
}) {
  const t = STRINGS[locale];
  const fa = locale === "fa";
  const [variantCode] = useChartVariant(pickDefaultVariant(payload.variants));
  const variant = payload.variants.find((v) => v.code === variantCode);

  const latest = React.useMemo<Latest | null>(() => {
    // Prefer the sub-year series when it carries this measure: its last
    // observation is the real latest reading.
    const sub = payload.subYear?.values[variantCode]?.["IRN"];
    if (sub && payload.subYear) {
      for (let i = sub.length - 1; i >= 0; i--) {
        if (sub[i] != null) {
          let prev: number | null = null;
          for (let j = i - 1; j >= 0; j--) {
            if (sub[j] != null) {
              prev = sub[j];
              break;
            }
          }
          const rate = isRateSeries(variantCode, variant?.unit ?? "", variant?.label ?? "");
          return {
            when: payload.subYear.labels[i],
            value: sub[i]!,
            delta:
              prev == null
                ? null
                : rate
                  ? sub[i]! - prev
                  : prev !== 0
                    ? ((sub[i]! - prev) / Math.abs(prev)) * 100
                    : null,
            points: rate,
            versus: null,
            cagr: null,
            cagrYears: null,
            subYear: true,
          };
        }
      }
    }
    const arr = payload.values[variantCode]?.["IRN"];
    if (!arr) return null;
    for (let i = payload.years.length - 1; i >= 0; i--) {
      if (arr[i] != null) {
        let prev: number | null = null;
        let prevIndex = -1;
        for (let j = i - 1; j >= 0; j--) {
          if (arr[j] != null) {
            prev = arr[j];
            prevIndex = j;
            break;
          }
        }
        const rate = isRateSeries(variantCode, variant?.unit ?? "", variant?.label ?? "");
        const gap = prevIndex >= 0 ? payload.years[i] - payload.years[prevIndex] : 1;
        let firstIndex = -1;
        for (let k = 0; k < arr.length; k++) {
          if (arr[k] != null) {
            firstIndex = k;
            break;
          }
        }
        let cagr: number | null = null;
        let cagrYears: number | null = null;
        if (!rate && firstIndex >= 0 && firstIndex < i) {
          const span = payload.years[i] - payload.years[firstIndex];
          const start = arr[firstIndex]!;
          if (span > 0 && start > 0 && arr[i]! > 0) {
            cagr = (arr[i]! / start) ** (1 / span) - 1;
            cagrYears = span;
          }
        }
        return {
          when: String(payload.years[i]),
          value: arr[i]!,
          delta:
            prev == null
              ? null
              : rate
                ? arr[i]! - prev
                : prev !== 0
                  ? ((arr[i]! - prev) / Math.abs(prev)) * 100
                  : null,
          points: rate,
          versus: gap === 1 || prevIndex < 0 ? null : String(payload.years[prevIndex]),
          cagr,
          cagrYears,
          subYear: false,
        };
      }
    }
    return null;
  }, [payload, variantCode]);

  if (!latest || !variant) return null;

  // Many series carry no unit column; the label's trailing parenthetical
  // ("… (annual %)") is the unit of record then.
  const loc = fa ? ("fa" as const) : ("en" as const);
  const unit = unitInline(variant.unit, loc, { iranOnly: true }) ?? unitFromLabel(variant.label, loc);
  const measureLabel =
    payload.variants.length === 1 && measureFallback
      ? measureFallback
      : friendlyVariantLabel(variant.label, locale, { code: variant.code, iranOnly: true });

  return (
    <section className="corner-frame rise-in border border-border/60 bg-card/40 p-4">
      <h2 className="data-label flex items-center gap-2">
        <span className="pulse-dot" style={{ color: "#2140E3" }} aria-hidden />
        {t.latestReading}
      </h2>
      {/* Number + unit inline, same size: the unit IS part of the reading. */}
      <div
        className="mt-3 font-data text-3xl font-light leading-tight tracking-tight"
        dir={fa ? "rtl" : "ltr"}
      >
        <CountUp
          value={latest.value}
          format="reading"
          locale={fa ? "fa" : "en"}
        />
        {unit ? (unit.tight && !fa ? unit.text : ` ${unit.text}`) : null}
      </div>
      {/* The measure is what the number means — second in hierarchy. */}
      <p className="mt-2 text-sm leading-snug text-foreground/90">
        {measureLabel}
      </p>
      <p className="font-data mt-1 text-xs text-muted-foreground" dir="ltr">
        {fa ? toPersianDigits(latest.when) : latest.when}
      </p>
      <div className="mt-2 flex items-center gap-2 opacity-80">
        <span className="data-label">{t.iranSeries}</span>
        {latest.delta != null ? (
          <>
            <span
              className="font-data text-[11px]"
              style={{
                color:
                  latest.delta >= 0 ? "oklch(0.596 0.145 163.225)" : "#E32128",
              }}
              dir="ltr"
            >
              {latest.delta >= 0 ? "+" : ""}
              {latest.delta.toFixed(1)}
              {latest.points ? (fa ? " واحد درصد" : " pp") : "%"}
            </span>
            <span className="data-label">
              {latest.subYear
                ? t.vsPrev
                : latest.versus
                  ? `${t.vsYear} ${fa ? toPersianDigits(latest.versus) : latest.versus}`
                  : t.vsPrevYear}
            </span>
          </>
        ) : null}
        {latest.cagr != null && latest.cagrYears != null && latest.cagrYears > 1 ? (
          <span className="data-label" dir="ltr">
            {(latest.cagr * 100).toFixed(1)}% {fa ? "سالانه" : "a year"} / {latest.cagrYears}
            {fa ? " سال" : " years"}
          </span>
        ) : null}
      </div>
    </section>
  );
}
