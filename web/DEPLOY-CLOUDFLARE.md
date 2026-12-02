# Deploy on Cloudflare

Static export. Public URLs do not change. The site no longer uses Vercel.

## Pages

Use the Pages **v3** build system (new projects already do).

| Setting | Value |
| --- | --- |
| Root directory | `web` |
| Build command | `npm run build` |
| Build output directory | `out` |
| Node.js | `22.23.4` |

Node is pinned in `web/.node-version`. Pages reads that file when the root directory is `web`. Leave the install command empty: `package-lock.json` is here, so Pages runs `npm ci`.

`npm run build` is one `next build`, then `node scripts/alias-encoded-slashes.mjs`. The script writes the slash-chart aliases into `out/` and fails the build if the export exceeds 20,000 files or 25 MiB on any file.

This repo's export is **8,093 files**. The largest file is 3.2 MiB (the Emami gold-coin CSV). Next.js 16 also emits about 25,000 `__next.*.txt` prefetch files; the script deletes those when the total would pass 20,000, and leaves the full-page `.txt` payloads. Links use `prefetch={false}` so browsers do not request the deleted files. Crawlers read the HTML. A click still navigates with the `.txt` payload.

`npm run build` finished in under a minute on Node 22 (compile plus 35 seconds to render all 4,827 routes on 3 workers). That fits the 20 minute Pages and Workers build limit.

No environment variables. `NEXT_PUBLIC_SITE_URL` defaults to `https://iranindata.org`. The build reads `catalog/` and `data/` from the repository root (the parent of `web/`). Connect this git repository and set the root directory to `web`. Do not point the project at a copy of `web/` with the data directory left out.

## Workers static assets

Workers Builds: same root directory, build command, and Node pin. Wrangler publishes `out/` using `web/wrangler.jsonc`.

```bash
cd web
npm ci
npm run build
npx wrangler deploy
```

Wrangler 4. Node 22.23.4 is already on the Workers build image (v3 default is 24; `.node-version` overrides it).

## Crawlers

`robots.txt` allows every user agent. Do not enable Bot Fight Mode, Super Bot Fight Mode, AI Crawl Control blocking, or a WAF rule that challenges or blocks bots. Do not turn on single-page-application fallback (missing URLs must stay 404).

## Redirects and headers

`public/_redirects` and `public/_headers` are copied into `out/`. They replace `vercel.json`: `/` → `/en` (307), `/charts` and `/attributions` and `/charts/:chartId` → the English URL (307), trailing slashes stripped (308), and the `Swine / pigs` chart id rewritten (200) onto `faostat__Swine_pigs__production`. Cache-Control and Content-Type for `/api/catalog`, `/api/search-index`, `/api/charts/*/csv`, `/llms.txt`, and `/llms-full.txt` match the old header rules.

Checked against `https://iranindata.org` with `wrangler pages dev` and `wrangler dev`. Status codes and redirect targets match for `/`, `/en`, `/fa`, trailing slashes, chart pages, CSVs, `llms.txt`, `llms-full.txt`, `robots.txt`, `sitemap.xml`, and both forms of the slash chart id (`%2F` and the underscore alias). CSV, catalog, search index, llms, robots, and sitemap bodies are the same bytes.

Differences from production:

- `/en.html` and `/index.html` redirect to the extensionless URL (308 on Pages, 307 on Workers). Production returns 404. `html_handling` is what serves `/en` from `en.html`.
- Vercel sends `Content-Disposition: inline; filename="..."`. Cloudflare does not. That header was not in `vercel.json`, and `_headers` allows 100 rules, not one per file.
- `/api/charts/faostat__Swine%20/%20pigs__production/csv` (the decoded slash, not the sitemap `%2F` URL) is `text/csv` with the long cache, because a `_headers` splat matches across slashes. Production serves that alias as `application/octet-stream` with `max-age=0`. The bytes are the same CSV. The sitemap URL matches production headers.
- Page HTML is smaller because `@vercel/analytics` is gone.
