"use client";

import * as React from "react";
import { useTheme } from "next-themes";

import { InteractiveChart } from "./interactive-chart";
import { useChartVariant } from "./chart-state";
import {
  buildLineOption,
  dataExtent,
  subYearExtent,
  seriesColor,
} from "@/lib/charts/line-option";
import {
  readChromeFromCss,
  LIGHT_CHROME,
  DARK_CHROME,
} from "@/lib/charts/palette";
import {
  friendlyVariantLabel,
  pickDefaultVariant,
} from "@/lib/charts/variant-labels";
import { reshapeAligned, type Grain, type RangeKey } from "@/lib/charts/period";
import { axisUnit, formatFull, labelUnitText } from "@/lib/charts/unit-format";
import {
  formatYearFor,
  calendarLabels,
  toPersianDigits,
  type CalendarSystem,
} from "@/lib/calendar";
import { countryNameFa } from "@/lib/i18n/countries-fa";
import { usePref } from "@/lib/use-pref";
import type { ChartPayload, SubYearSeries } from "@/lib/data/payload";
import type { ChartEventDetail, ChartLawDetail } from "@/lib/data/types";
import type { Locale } from "@/lib/i18n/config";

import { Switch } from "@/components/ui/switch";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";

interface ChartExplorerProps {
  payload: ChartPayload;
  locale: Locale;
  ssrSvg?: string;
  events?: ChartEventDetail[];
  /** Laws/regulations: the quiet grey annotation layer. */
  laws?: ChartLawDetail[];
  /** Other measures of this same subject, each a smaller chart. */
  secondary?: { code: string; label: string; unit: string; svg: string }[];
  primaryCode?: string;
}

const STRINGS = {
  en: {
    chart: "Chart",
    table: "Table",
    line: "Line",
    bar: "Bars",
    style: "Style",
    comparators: "Comparators",
    all: "All",
    calendar: "Calendar",
    measure: "Measure",
    year: "Year",
    period: "Period",
    unit: "Unit",
    visualizer: "Chart",
    projection: "Projection",
    eventLog: "Events",
    association: "Association",
    lag: "Lag",
    caveat: "Caveat",
    why: "Why this link",
    source: "Source",
    correlation: "Correlation",
    expectedCausation: "Expected causation",
    law: "Law",
    lawLog: "Related laws",
    lawsNote:
      "Laws related to this measure. Correlation = how closely this law tracks this measure's story. Expected causation = how strongly we would expect it to have moved the line. Neither is a claim of proof.",
    moreLaws: "more related laws",
  },
  fa: {
    chart: "نمودار",
    table: "جدول",
    line: "خطی",
    bar: "میله‌ای",
    style: "سبک",
    comparators: "کشورهای مقایسه",
    all: "همه",
    calendar: "تقویم",
    measure: "سنجه",
    year: "سال",
    period: "دوره",
    unit: "واحد",
    visualizer: "حالت نمایش",
    projection: "پیش‌بینی",
    eventLog: "رویدادها",
    association: "قوت ارتباط",
    lag: "تأخیر اثر",
    caveat: "ملاحظه",
    why: "چرایی این پیوند",
    source: "منبع",
    correlation: "همبستگی",
    expectedCausation: "علیت مورد انتظار",
    law: "قانون",
    lawLog: "قوانین مرتبط",
    lawsNote:
      "قوانین مرتبط با این سنجه. همبستگی یعنی این قانون تا چه اندازه با روند این سنجه همراه است، و علیت مورد انتظار یعنی تا چه اندازه انتظار داریم که این قانون نمودار را جابه‌جا کرده باشد. هیچ‌کدام ادعای اثبات نیست.",
    moreLaws: "قانون مرتبط دیگر",
  },
};

const FA_DATA_FONT = "var(--font-yekan), ui-sans-serif, sans-serif";
const EVENT_COLOR = "#CA8A04";
/** Laws: off-grey, deliberately quiet so it never competes with the data. */
const LAW_COLOR = "#8A8A8A";
// Computed at load so projection boundaries roll forward on their own each
// year; nothing here needs a manual New Year's update.
const NOW_YEAR = new Date().getFullYear();

const pad2 = (n: number) => String(n).padStart(2, "0");

export function ChartExplorer({
  payload,
  locale,
  ssrSvg,
  events = [],
  laws = [],
  secondary = [],
  primaryCode,
}: ChartExplorerProps) {
  const t = STRINGS[locale];
  const fa = locale === "fa";
  const { resolvedTheme } = useTheme();

  const [variantCode, setVariantCode] = useChartVariant(
    primaryCode || pickDefaultVariant(payload.variants)
  );
  const [grain, setGrain] = React.useState<Grain>("daily");
  const [range, setRange] = React.useState<RangeKey>(() => {
    const t = payload.subYear?.times;
    if (!t || t.length < 2) return "all";
    return t[t.length - 1] - t[0] > 366 * 5 * 86400000 ? "5Y" : "all";
  });
  const [calendar, setCalendar] = usePref<CalendarSystem>(
    "calendar",
    "gregorian"
  );
  const [comparatorsDefault, setComparatorsDefault] = usePref(
    "comparators",
    false
  );
  const [view, setView] = React.useState<"chart" | "table">("chart");
  const [chartType, setChartType] = usePref<"line" | "bar">(
    "chartType",
    "line"
  );
  const [mounted, setMounted] = React.useState(false);

  const hasIran = payload.countries.some((c) => c.iso === "IRN");

  // Only countries with actual data for the selected measure exist as chips.
  const comparators = React.useMemo(() => {
    const values = payload.values[variantCode] ?? {};
    return payload.countries.filter(
      (c) => c.iso !== "IRN" && values[c.iso]?.some((v) => v != null)
    );
  }, [payload, variantCode]);

  const [selected, setSelected] = React.useState<Set<string>>(new Set());
  const [touched, setTouched] = React.useState(false);

  React.useEffect(() => setMounted(true), []);
  React.useEffect(() => {
    if (!touched) {
      setSelected(
        comparatorsDefault ? new Set(comparators.map((c) => c.iso)) : new Set()
      );
    }
  }, [comparatorsDefault, comparators, touched]);

  // The switch reflects reality: on as soon as any comparator is plotted.
  const anyOn = selected.size > 0;

  const toggleCountry = (iso: string) => {
    setTouched(true);
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(iso)) next.delete(iso);
      else next.add(iso);
      return next;
    });
  };

  const toggleAll = (on: boolean) => {
    setTouched(true);
    setComparatorsDefault(on);
    setSelected(on ? new Set(comparators.map((c) => c.iso)) : new Set());
  };

  const activeCountries = React.useMemo(() => {
    const base = hasIran ? ["IRN"] : [];
    const chosen = comparators
      .filter((c) => selected.has(c.iso))
      .map((c) => c.iso);
    return hasIran ? [...base, ...chosen] : payload.countries.map((c) => c.iso);
  }, [hasIran, comparators, selected, payload.countries]);

  const formatYear = React.useMemo(
    () => formatYearFor(calendar, { persianDigits: fa }),
    [calendar, fa]
  );

  // Sub-year (time-axis) mode: real daily/monthly detail for this measure.
  // Tick labels stay Gregorian below year level (converting month/day into
  // other calendar systems would claim dates we haven't computed).
  const shownSub = React.useMemo(() => {
    const sub = payload.subYear;
    if (!sub) return undefined;
    const keys: { code: string; iso: string }[] = [];
    const columns: (number | null)[][] = [];
    for (const [code, byCountry] of Object.entries(sub.values)) {
      for (const [iso, arr] of Object.entries(byCountry)) {
        keys.push({ code, iso });
        columns.push(arr);
      }
    }
    const shaped = reshapeAligned(sub.times, columns, grain, range);
    const values: NonNullable<typeof sub>["values"] = {};
    keys.forEach((k, i) => {
      (values[k.code] ??= {})[k.iso] = shaped.columns[i];
    });
    return {
      times: shaped.times,
      labels: shaped.times.map((t) => new Date(t).toISOString().slice(0, 10)),
      values,
    };
  }, [payload.subYear, grain, range]);

  const subValues =
    chartType === "line" ? shownSub?.values[variantCode] : undefined;
  const timeMode = !!subValues && Object.keys(subValues).length > 0;

  const formatTime = React.useMemo(() => {
    return (ms: number, detail?: boolean) => {
      // ECharts places time-axis ticks in local time; read local parts so a
      // year boundary renders as "2013", not "2012/12/31".
      const d = new Date(ms);
      const y = d.getFullYear();
      const mo = d.getMonth() + 1;
      const day = d.getDate();
      let s: string;
      if (detail) s = `${y}/${pad2(mo)}/${pad2(day)}`;
      else if (mo === 1 && day === 1) s = String(y);
      else if (day === 1 || day === 15) s = `${y}/${pad2(mo)}`;
      else s = `${y}/${pad2(mo)}/${pad2(day)}`;
      return fa ? toPersianDigits(s) : s;
    };
  }, [fa]);

  const displayNames = React.useMemo(() => {
    if (!fa) return undefined;
    return Object.fromEntries(
      payload.countries.map((c) => [c.iso, countryNameFa(c.iso, c.name)])
    );
  }, [fa, payload.countries]);

  const dropdownVariants = payload.variants;
  const iranOnly =
    payload.countries.length === 1 && payload.countries[0]?.iso === "IRN";
  const variant = payload.variants.find((v) => v.code === variantCode);
  const variantDisplay = variant
    ? friendlyVariantLabel(variant.label, locale, { iranOnly, code: variant.code })
    : "";

  // Laws are already sorted strongest-first. A broad law (a VAT act) attaches to many
  /**
   * Which annotations get DRAWN on the chart. Not a count cap (capping "top N"
   * silently dropped whole eras) but a QUALITY threshold, so nothing is hidden for
   * being late in the list, only for being weak. Everything below the gate is still
   * listed in full beneath the chart, so nothing is lost, only un-drawn.
   *
   * LAWS must clear BOTH bars: relevant to this measure (> 2) AND genuinely
   * attributable to movement in it (>= 3). A marker is a claim on the line itself, so
   * correlation alone does not earn one. This is a deliberate, owner-chosen trade: it
   * cuts the drawn layer from 11,744 markers to 3,609 and leaves 380 of the 905
   * law-bearing charts with no marker at all. Their laws remain in the list below.
   */
  const isLawMarkerWorthy = React.useCallback(
    (a: { correlation: number; expectedCausation: number }) =>
      a.correlation > 2 && a.expectedCausation >= 3,
    []
  );
  /**
   * EVENTS keep their own gate: draw it if it is top-correlation (5) or we can actually
   * attribute movement to it (expectedCausation >= 3).
   */
  const isEventMarkerWorthy = React.useCallback(
    (a: { correlation: number; expectedCausation: number }) =>
      a.correlation >= 2 && (a.correlation >= 5 || a.expectedCausation >= 3),
    []
  );
  const markerLaws = React.useMemo(
    () => laws.filter(isLawMarkerWorthy),
    [laws, isLawMarkerWorthy]
  );
  const markerEvents = React.useMemo(
    () => events.filter(isEventMarkerWorthy),
    [events, isEventMarkerWorthy]
  );
  const [hoverLaw, setHoverLaw] = React.useState<number | null>(null);
  const lawTimer = React.useRef<ReturnType<typeof setTimeout> | null>(null);
  const handleLawHover = React.useCallback((idx: number | null) => {
    if (lawTimer.current) clearTimeout(lawTimer.current);
    if (idx == null) lawTimer.current = setTimeout(() => setHoverLaw(null), 150);
    else setHoverLaw(idx);
  }, []);
  const hoveredLaw = hoverLaw != null ? markerLaws[hoverLaw] : null;


  const option = React.useMemo(() => {
    const chrome = mounted
      ? readChromeFromCss()
      : resolvedTheme === "dark"
        ? DARK_CHROME
        : LIGHT_CHROME;
    return buildLineOption({
      payload,
      variantCode,
      countries: activeCountries,
      chrome,
      formatYear,
      dataFont: fa ? FA_DATA_FONT : undefined,
      chartType,
      unit: axisUnit(variant?.unit || labelUnitText(variant?.label), iranOnly, fa),
      displayNames,
      nowYear: NOW_YEAR,
      projectionLabel: t.projection,
      events: markerEvents.map((e) => ({
        year: e.year,
        title: (fa && e.titleFa) || e.title,
      })),
      laws: markerLaws.map((l) => ({
        year: l.year,
        title: fa ? l.titleFa : l.titleEn || l.titleFa,
      })),
      subYear: shownSub,
      formatTime,
    });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [payload, variantCode, activeCountries, formatYear, resolvedTheme, mounted, fa, chartType, variant, displayNames, markerEvents, markerLaws, formatTime, shownSub]);

  const zoomExtent = React.useMemo(
    () =>
      timeMode && shownSub
        ? subYearExtent(shownSub, variantCode, activeCountries)
        : dataExtent(payload, variantCode, activeCountries),
    [timeMode, shownSub, payload, variantCode, activeCountries]
  );

  // Event hover card (Overwatch-style: marker hover → details beside chart).
  const [hoverEvent, setHoverEvent] = React.useState<number | null>(null);
  const hoverTimer = React.useRef<ReturnType<typeof setTimeout> | null>(null);
  const handleEventHover = React.useCallback((idx: number | null) => {
    if (hoverTimer.current) clearTimeout(hoverTimer.current);
    if (idx == null) {
      hoverTimer.current = setTimeout(() => setHoverEvent(null), 150);
    } else {
      setHoverEvent(idx);
    }
  }, []);
  const hovered = hoverEvent != null ? markerEvents[hoverEvent] : null;

  // The log lists EVERY event, but only the strongest are drawn. Number a log row
  // with its real marker number so "03" on the chart is "03" in the log; events that
  // did not make the chart get a dot instead of a misleading number.
  const markerNo = React.useMemo(() => {
    const m = new Map<string, number>();
    markerEvents.forEach((e, i) => m.set(`${e.date}|${e.title}`, i + 1));
    return m;
  }, [markerEvents]);


  const chipName = (iso: string, fallback: string) =>
    fa ? countryNameFa(iso, fallback) : fallback;

  return (
    <section className="corner-frame bg-dotgrid panel-boot relative min-w-0 max-w-full border border-border/60 bg-card/40">
      {/* Panel header: identity left; view switcher with style beneath it */}
      <div className="flex items-start justify-between gap-4 border-b border-border/60 px-4 py-2.5">
        <span className="data-label pt-1.5">{t.visualizer}</span>
        <div className="flex flex-col items-end gap-2">
          <div
            role="tablist"
            className="flex overflow-hidden rounded-none border border-border/60"
          >
            {(["chart", "table"] as const).map((mode) => (
              <button
                key={mode}
                role="tab"
                aria-selected={view === mode}
                onClick={() => setView(mode)}
                className={`data-label px-3 py-1.5 transition-colors ${
                  view === mode
                    ? "bg-primary text-primary-foreground"
                    : "hover:bg-muted"
                }`}
              >
                {t[mode]}
              </button>
            ))}
          </div>
          {view === "chart" ? (
            <div
              role="tablist"
              aria-label={t.style}
              className="flex overflow-hidden rounded-none border border-border/50"
            >
              {(["line", "bar"] as const).map((type) => (
                <button
                  key={type}
                  role="tab"
                  aria-selected={chartType === type}
                  onClick={() => setChartType(type)}
                  className={`data-label px-2.5 py-1 text-[9px] transition-colors ${
                    chartType === type
                      ? "bg-secondary text-secondary-foreground"
                      : "text-muted-foreground hover:bg-muted"
                  }`}
                >
                  {t[type]}
                </button>
              ))}
            </div>
          ) : null}
        </div>
      </div>

      {/* Settings: measure and calendar only — style lives with the view. */}
      <div className="flex max-w-full flex-wrap items-end gap-x-4 gap-y-4 border-b border-border/60 px-4 py-3.5 sm:gap-x-10">
        {payload.subYear ? (
          <div className="flex flex-col gap-1.5">
            <span className="data-label">{fa ? "تواتر" : "Frequency"}</span>
            <div className="flex max-w-full flex-wrap border border-border/70">
              {(["daily", "weekly", "monthly"] as const).map((g) => (
                <button
                  key={g}
                  type="button"
                  onClick={() => setGrain(g)}
                  className={`data-label px-2 py-1 ${grain === g ? "bg-secondary text-secondary-foreground" : "text-muted-foreground"}`}
                >
                  {g === "daily" ? (fa ? "روزانه" : "Daily") : g === "weekly" ? (fa ? "هفتگی" : "Weekly") : fa ? "ماهانه" : "Monthly"}
                </button>
              ))}
            </div>
          </div>
        ) : null}
        {payload.subYear ? (
          <div className="flex flex-col gap-1.5">
            <span className="data-label">{fa ? "بازه" : "Range"}</span>
            <div className="flex max-w-full flex-wrap border border-border/70">
              {(["1M", "6M", "1Y", "5Y", "all"] as const).map((r) => (
                <button
                  key={r}
                  type="button"
                  onClick={() => setRange(r)}
                  className={`data-label px-2 py-1 ${range === r ? "bg-secondary text-secondary-foreground" : "text-muted-foreground"}`}
                >
                  {r === "all" ? (fa ? "همه" : "All") : r}
                </button>
              ))}
            </div>
          </div>
        ) : null}
        {dropdownVariants.length > 1 && (
          <div className="flex flex-col gap-1.5">
            <span className="data-label">{t.measure}</span>
            <Select
              value={variantCode}
              onValueChange={(v) => v && setVariantCode(v as string)}
            >
              <SelectTrigger size="sm" className="max-w-full text-xs whitespace-normal sm:max-w-72">
                <SelectValue>{variantDisplay}</SelectValue>
              </SelectTrigger>
              <SelectContent align="start" alignItemWithTrigger={false} className="w-[min(32rem,calc(100vw-1.5rem))]">
                {dropdownVariants.map((v) => (
                  <SelectItem key={v.code} value={v.code} className="text-xs">
                    {friendlyVariantLabel(v.label, locale, { iranOnly, code: v.code })}
                  </SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>
        )}
        <div className="flex flex-col gap-1.5">
          <span className="data-label">{t.calendar}</span>
          <Select
            value={calendar}
            onValueChange={(v) => v && setCalendar(v as CalendarSystem)}
          >
            <SelectTrigger size="sm" className="text-xs">
              <SelectValue>{calendarLabels[calendar][locale]}</SelectValue>
            </SelectTrigger>
            <SelectContent>
              {(Object.keys(calendarLabels) as CalendarSystem[]).map((c) => (
                <SelectItem key={c} value={c} className="text-xs">
                  {calendarLabels[c][locale]}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </div>

      {/* Comparators: master switch + per-country chips */}
      {hasIran && comparators.length > 0 ? (
        <div className="flex flex-wrap items-center gap-x-3 gap-y-2 border-b border-border/60 px-4 py-2.5">
          <label className="flex cursor-pointer items-center gap-2">
            <span className="data-label">{t.comparators}</span>
            <Switch checked={anyOn} onCheckedChange={toggleAll} />
          </label>
          <span className="mx-1 h-4 w-px bg-border/70" aria-hidden />
          <CountryChip
            name={chipName("IRN", payload.countries.find((c) => c.iso === "IRN")?.name ?? "Iran")}
            color={seriesColor("IRN", payload)}
            active
            pinned
          />
          {comparators.map((c) => (
            <CountryChip
              key={c.iso}
              name={chipName(c.iso, c.name)}
              color={seriesColor(c.iso, payload)}
              active={selected.has(c.iso)}
              onClick={() => toggleCountry(c.iso)}
            />
          ))}
        </div>
      ) : null}

      {/* Body */}
      {view === "chart" ? (
        <div className="relative px-2 py-3">
          <InteractiveChart
            option={option}
            ssrSvg={ssrSvg}
            height={430}
            zoomExtent={zoomExtent}
            timeAxis={timeMode}
            onEventHover={markerEvents.length ? handleEventHover : undefined}
            onLawHover={markerLaws.length ? handleLawHover : undefined}
          />
          {variant ? (
            <p className="data-label px-2 pt-1">
              {variantDisplay}
              {axisUnit(variant.unit, iranOnly, fa)
                ? ` · ${axisUnit(variant.unit, iranOnly, fa)}`
                : ""}
            </p>
          ) : null}
          {primaryCode && variantCode !== primaryCode ? (
            <button
              type="button"
              onClick={() => setVariantCode(primaryCode)}
              className="data-label mx-2 mt-2 border border-border px-2 py-1"
            >
              {fa ? "بازگشت به نمودار اصلی" : "Back to the main chart"}
            </button>
          ) : null}
          {secondary.length > 0 ? (
            <div className="mt-4 grid gap-3 border-t border-border/60 px-2 pt-4 sm:grid-cols-2">
              {secondary.map((s) => (
                <figure key={s.code} className="border border-border/70 bg-card/40 p-2">
                  <figcaption className="mb-1 flex items-start justify-between gap-2">
                    <span>
                      <span className="block text-sm">{s.label}</span>
                      {s.unit ? <span className="data-label">{s.unit}</span> : null}
                    </span>
                    <button
                      type="button"
                      onClick={() => setVariantCode(s.code)}
                      className="data-label shrink-0 border border-border px-2 py-1"
                    >
                      {variantCode === s.code
                        ? fa
                          ? "در حال نمایش"
                          : "Showing"
                        : fa
                          ? "بزرگ‌نمایی"
                          : "Full size"}
                    </button>
                  </figcaption>
                  <div
                    className="chart-ssr overflow-hidden"
                    dangerouslySetInnerHTML={{ __html: s.svg }}
                  />
                </figure>
              ))}
            </div>
          ) : null}
          {hoveredLaw && !hovered ? (
            <div
              className="rise-in pointer-events-none absolute top-4 z-10 w-72 max-w-[70%] border bg-card/95 p-3 shadow-lg backdrop-blur-sm"
              style={{
                insetInlineEnd: 16,
                borderColor: "color-mix(in oklch, #8A8A8A 45%, transparent)",
              }}
              dir={fa ? "rtl" : "ltr"}
              role="status"
            >
              <div className="flex items-baseline gap-2">
                <span className="data-label text-[10px] text-muted-foreground">
                  {t.law}
                </span>
                <span className="font-data text-[11px] text-muted-foreground" dir="ltr">
                  {fa ? toPersianDigits(hoveredLaw.year) : hoveredLaw.year}
                </span>
                <ConfidenceBadge correlation={hoveredLaw.correlation} expectedCausation={hoveredLaw.expectedCausation} muted t={t} />
              </div>
              <p className="mt-1.5 text-sm font-medium leading-snug">
                {fa ? hoveredLaw.titleFa : hoveredLaw.titleEn || hoveredLaw.titleFa}
              </p>
              {(fa ? hoveredLaw.summaryFa : hoveredLaw.summaryEn) ? (
                <p className="mt-1.5 line-clamp-3 text-xs leading-relaxed text-muted-foreground">
                  {fa ? hoveredLaw.summaryFa : hoveredLaw.summaryEn}
                </p>
              ) : null}
              {(fa && hoveredLaw.justificationFa) || hoveredLaw.justification ? (
                <p className="mt-1.5 line-clamp-3 text-xs leading-relaxed text-muted-foreground">
                  {(fa && hoveredLaw.justificationFa) || hoveredLaw.justification}
                </p>
              ) : null}
              {(fa && hoveredLaw.caveatsFa) || hoveredLaw.caveats ? (
                <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed">
                  <span className="data-label text-muted-foreground">{t.caveat}: </span>
                  <span className="text-muted-foreground">
                    {(fa && hoveredLaw.caveatsFa) || hoveredLaw.caveats}
                  </span>
                </p>
              ) : null}
            </div>
          ) : null}
          {hovered ? (
            <div
              className="rise-in pointer-events-none absolute top-4 z-10 w-72 max-w-[70%] border bg-card/95 p-3 shadow-lg backdrop-blur-sm"
              style={{
                insetInlineEnd: 16,
                borderColor: "color-mix(in oklch, #CA8A04 45%, transparent)",
              }}
              dir={fa ? "rtl" : "ltr"}
              role="status"
            >
              <div className="flex items-baseline gap-2">
                <span
                  className="font-data text-[10px]"
                  style={{ color: EVENT_COLOR }}
                >
                  {String((hoverEvent ?? 0) + 1).padStart(2, "0")}
                </span>
                <span className="font-data text-[11px] text-muted-foreground" dir="ltr">
                  {fa ? toPersianDigits(hovered.year) : hovered.year}
                </span>
                <ConfidenceBadge correlation={hovered.correlation} expectedCausation={hovered.expectedCausation} t={t} />
              </div>
              <p className="mt-1.5 text-sm font-medium leading-snug">
                {(fa && hovered.titleFa) || hovered.title}
              </p>
              {(fa && hovered.descriptionFa) ||
              hovered.description ||
              hovered.justification ? (
                <p className="mt-1.5 line-clamp-4 text-xs leading-relaxed text-muted-foreground">
                  {(fa && hovered.descriptionFa) ||
                    hovered.description ||
                    hovered.justification}
                </p>
              ) : null}
              {(fa && hovered.caveatsFa) || hovered.caveats ? (
                <p className="mt-1.5 line-clamp-2 text-xs leading-relaxed">
                  <span className="data-label" style={{ color: EVENT_COLOR }}>
                    {t.caveat}:{" "}
                  </span>
                  <span className="text-muted-foreground">
                    {(fa && hovered.caveatsFa) || hovered.caveats}
                  </span>
                </p>
              ) : null}
            </div>
          ) : null}
        </div>
      ) : (
        <DataTable
          payload={payload}
          variantCode={variantCode}
          countries={activeCountries}
          formatYear={formatYear}
          yearLabel={payload.subYear ? t.period : t.year}
          unitLabel={t.unit}
          unit={variant?.unit || labelUnitText(variant?.label)}
          fa={fa}
          subYear={payload.subYear}
          displayNames={displayNames}
        />
      )}

      {/* Event log: numbered to match the chart markers */}
      {events.length ? (
        <div className="border-t border-border/60 px-4 py-4">
          <h3 className="data-label">{t.eventLog}</h3>
          <ol className="mt-3 space-y-2">
            {events.map((e, i) => (
              <li key={`${e.date}-${i}`}>
                <details className="group border border-border/50 bg-background/40">
                  <summary className="flex cursor-pointer flex-wrap items-baseline gap-x-3 gap-y-1 px-3 py-2 transition-colors hover:bg-muted/40">
                    <span className="font-data text-[10px] text-[#CA8A04]">
                      {markerNo.has(`${e.date}|${e.title}`)
                        ? String(markerNo.get(`${e.date}|${e.title}`)).padStart(2, "0")
                        : "\u00b7\u00b7"}
                    </span>
                    <span className="font-data text-[11px] text-muted-foreground" dir="ltr">
                      {fa ? toPersianDigits(e.year) : e.year}
                    </span>
                    <span className="min-w-0 flex-1 text-sm">
                      {(fa && e.titleFa) || e.title}
                    </span>
                    <ConfidenceBadge
                      correlation={e.correlation}
                      expectedCausation={e.expectedCausation}
                      t={t}
                    />
                  </summary>
                  <div className="space-y-2 border-t border-border/40 px-3 py-3 text-xs leading-relaxed text-muted-foreground">
                    {(fa && e.descriptionFa) || e.description ? (
                      <p>{(fa && e.descriptionFa) || e.description}</p>
                    ) : null}
                    <p>
                      <span className="data-label">{t.why}: </span>
                      {(fa && e.justificationFa) || e.justification}
                    </p>
                    {(fa && e.caveatsFa) || e.caveats ? (
                      <p>
                        <span className="data-label text-[#CA8A04]">
                          {t.caveat}:{" "}
                        </span>
                        {(fa && e.caveatsFa) || e.caveats}
                      </p>
                    ) : null}
                    <div className="flex flex-wrap gap-x-6 gap-y-1">
                      {(fa && e.lagFa) || e.lag ? (
                        <span className="data-label">
                          {t.lag}: {(fa && e.lagFa) || e.lag}
                        </span>
                      ) : null}
                      {e.sourceUrl ? (
                        <a
                          href={e.sourceUrl.split(" ; ")[0]}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="data-label underline decoration-border underline-offset-2 hover:text-foreground"
                        >
                          {t.source}: {e.sourceName || "link"}
                        </a>
                      ) : null}
                    </div>
                  </div>
                </details>
              </li>
            ))}
          </ol>
        </div>
      ) : null}

      {/* Related laws: the strongest few are markers on the chart; ALL of them are
          listed here, so raising the on-chart threshold never hides data. */}
      {laws.length ? (
        <div className="border-t border-border/60 px-4 py-4">
          <h3 className="data-label" style={{ color: LAW_COLOR }}>
            {t.lawLog}
          </h3>
          <p className="mt-1 text-xs leading-relaxed text-muted-foreground">
            {t.lawsNote}
          </p>
          <ol className="mt-3 space-y-2">
            {laws.map((l, i) => (
              <li key={`${l.lawId}-${i}`}>
                <details className="group border border-border/50 bg-background/40">
                  <summary className="flex cursor-pointer flex-wrap items-baseline gap-x-3 gap-y-1 px-3 py-2 transition-colors hover:bg-muted/40">
                    <span className="font-data text-[11px] text-muted-foreground" dir="ltr">
                      {fa ? toPersianDigits(l.year) : l.year}
                    </span>
                    <ConfidenceBadge correlation={l.correlation} expectedCausation={l.expectedCausation} muted t={t} />
                    <span className="flex-1 text-sm leading-snug">
                      {fa ? l.titleFa : l.titleEn || l.titleFa}
                    </span>
                  </summary>
                  <div className="space-y-1.5 px-3 pb-3 text-xs leading-relaxed text-muted-foreground">
                    {(fa ? l.summaryFa : l.summaryEn) ? (
                      <p>{fa ? l.summaryFa : l.summaryEn}</p>
                    ) : null}
                    {(fa && l.justificationFa) || l.justification ? (
                      <p>
                        <span className="data-label">{t.why}: </span>
                        {(fa && l.justificationFa) || l.justification}
                      </p>
                    ) : null}
                    {(fa && l.caveatsFa) || l.caveats ? (
                      <p>
                        <span className="data-label" style={{ color: LAW_COLOR }}>
                          {t.caveat}:{" "}
                        </span>
                        {(fa && l.caveatsFa) || l.caveats}
                      </p>
                    ) : null}
                    {(fa && l.lagFa) || l.lag ? (
                      <span className="data-label">
                        {t.lag}: {(fa && l.lagFa) || l.lag}
                      </span>
                    ) : null}
                  </div>
                </details>
              </li>
            ))}
          </ol>
        </div>
      ) : null}
    </section>
  );
}

function ScoreBars({
  score,
  color,
}: {
  score: number;
  color: string;
}) {
  return (
    <span className="flex gap-0.5" dir="ltr" aria-label={`${score}/5`}>
      {[1, 2, 3, 4, 5].map((n) => (
        <span
          key={n}
          className="inline-block h-2.5 w-1"
          style={{
            backgroundColor:
              n <= score
                ? color
                : "color-mix(in oklch, currentColor 15%, transparent)",
          }}
        />
      ))}
    </span>
  );
}

/**
 * Two scores, never one. A single "confidence" number conflates two different
 * questions and scored the White Revolution 1/5 against Iran's GDP: its causal
 * channel is diffuse (low ATTRIBUTION) but it is central to the story (high
 * RELEVANCE). Both are shown, always, so a strong-but-uncausal link reads honestly.
 */
function ConfidenceBadge({
  correlation,
  expectedCausation,
  muted = false,
  t,
}: {
  correlation: number;
  expectedCausation: number;
  muted?: boolean;
  t: (typeof STRINGS)["en"];
}) {
  const on = muted ? LAW_COLOR : EVENT_COLOR;
  return (
    <span className="flex flex-wrap items-center gap-x-3 gap-y-1">
      <span className="flex items-center gap-1.5">
        <span className="data-label text-[9px] text-muted-foreground">
          {t.correlation}
        </span>
        <ScoreBars score={correlation} color={on} />
      </span>
      <span className="flex items-center gap-1.5">
        <span className="data-label text-[9px] text-muted-foreground">
          {t.expectedCausation}
        </span>
        <ScoreBars
          score={expectedCausation}
          color="color-mix(in oklch, currentColor 45%, transparent)"
        />
      </span>
    </span>
  );
}


function CountryChip({
  name,
  color,
  active,
  pinned,
  onClick,
}: {
  name: string;
  color: string;
  active: boolean;
  pinned?: boolean;
  onClick?: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      disabled={pinned}
      aria-pressed={active}
      className={`flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] transition-all ${
        active
          ? "border-foreground/25 bg-muted/60 text-foreground"
          : "border-border/60 text-muted-foreground opacity-55 hover:opacity-90"
      } ${pinned ? "cursor-default" : "cursor-pointer"}`}
    >
      <span
        className="inline-block size-2 rounded-full transition-opacity"
        style={{ backgroundColor: color, opacity: active ? 1 : 0.4 }}
      />
      {name}
    </button>
  );
}

function DataTable({
  payload,
  variantCode,
  countries,
  formatYear,
  yearLabel,
  unitLabel,
  unit,
  fa,
  subYear,
  displayNames,
}: {
  payload: ChartPayload;
  variantCode: string;
  countries: string[];
  formatYear: (y: number) => string;
  yearLabel: string;
  unitLabel: string;
  unit: string;
  fa: boolean;
  subYear?: SubYearSeries;
  displayNames?: Record<string, string>;
}) {
  const nameOf = new Map(payload.countries.map((c) => [c.iso, c.name]));

  // Sub-year series show every observation (daily/monthly), newest first.
  const subVals = subYear?.values[variantCode];
  const useSub = !!subVals && Object.keys(subVals).length > 0;

  const values = useSub ? subVals! : (payload.values[variantCode] ?? {});
  const cols = countries.filter((iso) => values[iso]);
  const rows = useSub
    ? subYear!.labels
        .map((label, i) => ({ key: label, i }))
        .filter(({ i }) => cols.some((iso) => values[iso][i] != null))
        .reverse()
    : payload.years
        .map((y, i) => ({ key: formatYear(y), i }))
        .filter(({ i }) => cols.some((iso) => values[iso][i] != null))
        .reverse();

  return (
    <div>
      {/* What the numbers ARE — nobody should wonder "42,000 what?" */}
      {unit ? (
        <p className="data-label border-b border-border/40 px-4 py-2">
          {unitLabel}: <span className="normal-case">{unit}</span>
        </p>
      ) : null}
      <div className="max-h-[480px] min-w-0 max-w-full overflow-x-auto" dir="ltr">
        <table className="w-full text-xs">
          <thead className="sticky top-0 bg-card">
            <tr className="border-b border-border/60">
              <th className="data-label px-4 py-2 text-start">{yearLabel}</th>
              {cols.map((iso) => (
                <th key={iso} className="data-label px-4 py-2 text-end">
                  {displayNames?.[iso] ?? nameOf.get(iso) ?? iso}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map(({ key, i }) => (
              <tr
                key={key}
                className="border-b border-border/40 transition-colors hover:bg-muted/50"
              >
                <td className="font-data px-4 py-1.5">
                  {fa && useSub ? toPersianDigits(key) : key}
                </td>
                {cols.map((iso) => (
                  <td
                    key={iso}
                    className="font-data px-4 py-1.5 text-end tabular-nums"
                  >
                    {values[iso][i] != null ? formatFull(values[iso][i]!) : "–"}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
