import type { MetadataRoute } from "next";

import { getCatalog, getChartMeta } from "@/lib/data/catalog";
import { locales } from "@/lib/i18n/config";

export const dynamic = "force-static";
export const revalidate = false;

const BASE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "https://iranindata.org";

export default function sitemap(): MetadataRoute.Sitemap {
  const entries: MetadataRoute.Sitemap = [];
  for (const locale of locales) {
    entries.push(
      { url: `${BASE_URL}/${locale}`, changeFrequency: "weekly", priority: 1 },
      {
        url: `${BASE_URL}/${locale}/charts`,
        changeFrequency: "weekly",
        priority: 0.9,
      },
      {
        url: `${BASE_URL}/${locale}/attributions`,
        changeFrequency: "yearly",
        priority: 0.3,
      }
    );
  }
  for (const e of getCatalog()) {
    for (const locale of locales) {
      let lastModified: Date | undefined;
      const asDate = (raw: string | undefined): Date | undefined => {
        if (!raw) return undefined;
        const year = raw.match(/^((?:19|20)\d{2})/);
        if (!year) return undefined;
        const iso = /^\d{4}-\d{2}-\d{2}/.test(raw)
          ? raw.slice(0, 10)
          : /^\d{4}\/\d{2}\/\d{2}$/.test(raw)
            ? raw.replace(/\//g, "-")
            : `${year[1]}-07-01`;
        const date = new Date(iso);
        return Number.isNaN(date.getTime()) ? undefined : date;
      };
      try {
        const meta = getChartMeta(e.chart_id) as { last_updated?: string };
        lastModified = asDate(meta.last_updated);
      } catch {
        lastModified = undefined;
      }
      if (!lastModified) lastModified = asDate(e.year_range?.[1]);
      entries.push({
        url: `${BASE_URL}/${locale}/charts/${encodeURIComponent(e.chart_id)}`,
        changeFrequency: "monthly",
        priority: 0.7,
        lastModified,
      });
    }
  }
  return entries;
}
