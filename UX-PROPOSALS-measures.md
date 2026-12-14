# How one page should show several measures

Written 14 December 2026. No layout change has been shipped. These proposals are for the pages that already put different measures of one subject in a single dropdown (about 433 live pages: FAO area, yield and production; kilograms and calories; a World Bank level and the same thing as a share). They are not a proposal to split those pages, and they are not a proposal for the province and sector breakdowns.

The mockups use Iran's own rows.

- Apples, production, area harvested and yield, FAOSTAT, 1961–2024, from `data/charts/faostat__Apples__production/data.csv`.
- Agricultural land in square kilometres and as a share of land area, World Bank WDI, 1961–2023, from `data/charts/wdi__AG.LND.AGRI/data.csv`.

Screenshots are in `docs/ux/measures/`.

## What the reference sites actually do

**Our World in Data.** A topic page such as [Crop Yields](https://ourworldindata.org/crop-yields) is a list of separate charts, each with its own URL. The [cereal yield grapher](https://ourworldindata.org/grapher/cereal-yield), fetched 14 December 2026, is one measure: tonnes per hectare, stated in the page text, with unit, date range, last updated (23 November 2026) and next update in the HTML. A sibling `.csv` and `.metadata.json` sit on the same path. Grapher can also facet one chart by metric (`facet=metric` in the [chart API](https://docs.owid.io/projects/etl/api/chart-api/)), with an optional shared y-axis. Their 2023 redesign notes that splitting into small multiples is a setting, not the default, and that full-screen is how you read a small chart ([redesign note](https://ourworldindata.org/redesigning-our-interactive-data-visualizations)).

**FAOSTAT.** Area harvested, yield and production are three elements of one domain (QCL), not three publications. The query UI makes you pick the element. The bulk file keeps them as rows. FAO does not draw the three on one chart.

**World Bank.** [DataBank](https://databank.worldbank.org/FAQ/Html/DataBank-FAQ.html) puts country, series and time on an x-axis, a y-axis, or a "page". The chart shows one page at a time, which is why a chart of several indicators looks empty until you change the page control. [Data360](https://data360.worldbank.org/en/indicator/WB_WDI_AG_LND_AGRI_ZS), still in beta on 14 December 2026, is a profile of one indicator. The classic indicator page is also one series, with related indicators as other URLs.

**FRED.** The [CPI-U page](https://fred.stlouisfed.org/series/CPIAUCSL), fetched 14 December 2026, is one series. Units and frequency are sentences next to the chart ("Index 1982-1984=100, Seasonally Adjusted", "Monthly"). The latest observations are a small table. A static PNG of the graph is a separate URL. Related series are links, not extra lines. You can add another series with a formula, but the published page does not.

**IMF DataMapper.** One indicator at a time (map, line, or rank). A country profile lists related indicators. The help PDF still describes the 2019 tool: pick a dataset, then a group, then one indicator.

**Eurostat Data Browser.** A line chart takes at most 24 lines. Dimensions are assigned to the x-axis, the legend, or a leftover "page". If nothing is highlighted, the browser draws one series so the chart is not blank ([line chart guide](https://ec.europa.eu/eurostat/web/user-guides/data-browser/data-selection-display/line-charts)).

**ONS.** The [small-multiples guidance](https://service-manual.ons.gov.uk/data-visualisation/chart-types/small-multiple-charts) says: use them when one chart is too crowded, keep the same scale on every panel, stop at 12 panels, and put the comparison you care about inside the panel rather than across panels. Their own research is that people spend about three minutes on a page and often never touch an interactive control, so the release should show the point rather than hide it behind a switch ([ONS Digital, 2021](https://digitalblog.ons.gov.uk/2021/08/19/why-less-interactivity-can-be-more/)). The Analysis Function requires a text alternative that does the same job as the chart: a table if the reader is meant to read values, a sentence if they are meant to take a message ([chart guidance](https://analysisfunction.civilservice.gov.uk/policy-store/data-visualisation-charts/)).

**Economist and FT desks.** Both desks treat a chart as one claim. A second unit gets a second chart, or a small chart beside the main one. A dual axis is a last resort and usually a mistake, because the slopes are an artefact of the two scales. The FT visual vocabulary uses small multiples when the series are comparable, and a large chart plus a small one when one series is the claim.

**What that implies here.** These sites either give each measure its own URL (OWID grapher, FRED, World Bank indicator, IMF) or they show several panels on one page (OWID facets, ONS small multiples, a newspaper spread). Roham has ruled out new URLs for these 433 pages. A dropdown that hides the other measures is the pattern DataBank and Eurostat use for a "page" dimension, and it is the pattern this site already has. The research does not support keeping that as the only way to see the other measures.

A shared y-axis is also wrong for this set. Hectares, kilograms per hectare and tonnes are not the same quantity. ONS wants a shared scale only when the panels are comparable. They are not.

## Proposal A. Segmented tabs, with the unit on the tab

One chart. The control is a row of buttons, not a select menu. Each button names the measure and the unit: "Production / tonnes", "Area harvested / hectares", "Yield / kg/ha". The page opens on the measure named in the title. A table under the chart lists every measure, its unit, its year span and its latest Iran value. The CSV is unchanged.

![Tabs on Apples production and agricultural land](docs/ux/measures/tabs.png)

**How it works.** The server renders the title measure, as it does now. Choosing a tab swaps the series in the chart the page already has. The table is in the HTML whether or not anyone clicks.

**Pros.** Closest to the current page, so the smallest change. The unit is visible before you open a menu. One large chart is easy to read. Works for a page with two measures or with five.

**Cons.** You still see one measure at a time. ONS's own traffic says a lot of readers never use the control, so area and yield stay unseen. A crawler that only reads the visible chart misses the other lines unless the table is good enough to stand in for them.

**Mobile.** The tab row scrolls sideways. Labels with a unit wrap onto two lines or get cut off. The chart stays full width.

**SEO and LLMs.** One URL. The default chart is in the first HTML. Every measure is crawlable if the table and the CSV are, which they can be. An LLM that quotes the visible chart will quote production and ignore yield unless it reads the table. Do not put the other charts in `display:none` and call that crawlable. Some extractors skip hidden nodes.

**Effort.** Small. It is the existing chart, a clearer control, a default that follows the title, and a table.

## Proposal B. Small multiples, equal panels, separate axes

Every measure is a chart, the same size, in a row. Each panel has its own y-axis and its unit in the heading. Nothing is behind a control. One URL.

![Equal small multiples](docs/ux/measures/multiples.png)

**How it works.** The server renders one SVG per measure, Iran by default, comparators still opt-in and applied to every panel. The x-axis is the shared years. The y-axes are independent. A table of latest values sits below, as in A.

**Pros.** You cannot miss a measure. That is what the ONS research argues for. Each unit is honest. An LLM and a crawler see every line in the HTML. Good for the common case of two or three measures.

**Cons.** The page title says "Apples, Production", but production is the same size as area and yield. On a phone, three charts is a long scroll before anything else. ONS caps this at 12 panels and wants a shared scale, which we cannot use. Pages with five price variants (index, local currency, standardised local currency, dollars, archive) become a wall of charts. Equal panels also invite a false comparison: a steep yield line and a steep production line look like the same event.

**Mobile.** One column. Production, then area, then yield, each full width. Readable, long.

**SEO and LLMs.** The strongest of the four for machines. Every series is a visible figure with a heading and a unit, on one URL, in the first response. The CSV still holds the rows. `lastModified` and the Dataset JSON-LD stay on the page, with one `variableMeasured` entry per measure.

**Effort.** Medium. The page already knows how to render one SVG on the server. It would render two or three. The client chart has to stay in sync if a reader turns a comparator on.

## Proposal C. A primary chart, and the other measures as smaller charts

The measure named in the title is a large chart. The others are smaller charts under it, always visible, each with its own axis and unit. The latest Iran reading of the primary measure stays in the line under the title.

![Primary chart with secondary measures](docs/ux/measures/primary.png)

![The same layout on a narrow screen](docs/ux/measures/primary-mobile.png)

**How it works.** Server-render the large chart for the title measure, and a smaller SVG for each other measure. Clicking a small chart can enlarge it into the primary slot, but the reader does not have to. Comparators apply to the primary chart. The small charts stay Iran-only unless the reader asks for them. Below, the same table as A: every measure, unit, years, latest value. The full CSV remains one download.

**Pros.** The page still has one claim, which is how the FT and Economist desks work, and how this site's titles already work ("Apples, Production", not "Apples, three things"). The other measures are on the page, with honest axes, which is the ONS point. Two units that must not share a scale (square kilometres and percent of land) sit in different frames, so the 2005 drop in Iran's reported agricultural area is obvious in both and is not an accident of a dual axis. Machines see every chart in the HTML.

**Cons.** The secondary charts are small. A precise read of yield means looking at the table or enlarging that panel. A page with more than about five other measures should not grow a sixth chart: the rest stay in the table, with the unit in the row. The land-share panel in the mockup is drawn from zero, which flattens a series that only moves between about 28% and 40%. That is the current axis rule. A percentage should not be anchored at zero. That fix is separate from this layout and should happen whichever proposal is chosen.

**Mobile.** The large chart is full width. The smaller ones stack, or sit two-up when they fit. The title measure is the first thing on the screen. See the mobile screenshot.

**SEO and LLMs.** One URL. The default chart is the first figure in the HTML, which is what a social preview and a skim-reader get. The other figures are also in the HTML, with headings, so an LLM can quote yield without clicking. The table gives exact latest values, which an SVG path does not. No new sitemap URLs. No cloaking.

**Effort.** Medium, and mostly the same work as B. The difference is hierarchy: one chart is the page, the others are supporting. That matches `renderChartSvg` as it exists. The interactive chart stays on the primary panel.

## Proposal D. The table is the index, the chart follows the row

Every measure is a row: name, unit, years, latest value. One chart above shows the marked row, which opens as the title measure. The row is the control.

![Table of measures, one chart](docs/ux/measures/table.png)

**How it works.** Same server-rendered default chart as today. The table is the complete list, in the HTML, with units. Selecting a row redraws the chart. This is DataBank's "page" dimension and Eurostat's highlight, made visible instead of buried in a menu.

**Pros.** Scales to eight measures without eight charts. The unit is a column, so it cannot be forgotten. A crawler and an LLM get a clean table, which is a better quote than an SVG. Easiest to make accessible: the table is the text alternative the Analysis Function asks for.

**Cons.** It is still one chart. Area and yield are numbers in a row, not lines, until someone selects them. That fails the ONS finding that people do not use the control. It also fails the request to see the measures. The table is necessary in every proposal. It is not enough on its own for a site whose pages are charts.

**Mobile.** The chart is full width. The table stacks or scrolls. Fine, and no better than A.

**SEO and LLMs.** One URL, one server-rendered chart, and the best plain-text listing of the measures. Weak if the model only describes the figure.

**Effort.** Small. It is proposal A with the control moved into the table.

## What I would not do

Do not put hectares and tonnes on one axis, or square kilometres and a percentage on two axes of one chart. The slopes will lie. FAO does not do it, FRED does not do it, and the newspaper desks treat a dual axis as a failure of editing.

Do not split these 433 pages. That was tried for FAO production on 14 July 2026 and folded back the same day. The URL stays.

Do not use this layout for provinces, sectors, ages or agencies. Those are slices of one measure. A different question, still open.

## Recommendation

**Proposal C.** The title measure is the large chart. The other measures are smaller charts on the same page, each with its own axis and its unit in the heading. A table under them lists every measure with its latest value, for accessibility and for anything that cannot read an SVG.

C is the one that satisfies the constraint that actually binds: one URL, the measure the title names is what the page is about, and a reader who never touches a control still sees area and yield. A and D leave those measures in a table. B shows them, then gives them equal weight with the title, and gets long as soon as a price page has five variants.

Ship C only for pages whose variants are different measures (different units). Leave a page that is one measure in several currencies on the single chart, with the unit written on the control. Cap the small charts at four. Anything past that stays in the table.

The y-axis rule is independent: anchor at zero for a level that grows from a small base, and do not anchor a rate or a narrow percentage. The land-share panel in the mockup shows what zero-anchoring does to a series that lives between 28% and 40%.

## Not this decision

Daily dollar and gold-coin pages are a different problem. The daily points stay on the chart. A Daily / Weekly / Monthly switch defaults to Daily. Weekly and monthly are aggregates, close of period, and they are options. A range control (1M, 6M, 1Y, 5Y, All) is how the daily view stays readable. Gold opens on the close. The same rule elsewhere: if the data is daily, the page can offer a coarser view, and it does not hide the daily one.
