# Data-calculation audit

Read-only audit of the repo that builds [iranindata.org](https://iranindata.org), as of 15 December 2026. Nothing on `main` was changed, and nothing was deployed. The parallel-rate refresh and the leaked chart descriptions are being fixed on another branch. Those two defects are recorded here because they change what a reader thinks a number means. This file does not implement either fix.

Live pages were recomputed from `data/charts/*/data.csv` with the same rules as the site: last row wins for a given year, the default series is chosen as in `web/src/lib/charts/modality.ts`, and the badge is `(latest - previous non-null) / abs(previous) * 100`, labeled "vs. prior year" on annual series and "vs. prior reading" on daily series (`web/src/components/charts/latest-reading.tsx`).

World Bank figures below are the API vintage last updated 11 November 2026.

## Issues

Sorted by severity. A class that hits many pages is one row, with the count and the worst exact case.

| Sev. | Page | Series | Shown | Correct | Evidence | Root cause | Fix |
|---|---|---|---|---|---|---|---|
| Wrong number | [GDP growth](https://iranindata.org/en/charts/wdi__NY.GDP.MKTP.KD) and 25 other rate pages | `NY.GDP.MKTP.KD.ZG` | 2025 growth **-2.826%**, badge **-177.1% vs. prior year** | Growth of **-2.826%** is the World Bank figure. The badge is the percent change of that percent: ( -2.826 - 3.663 ) / 3.663 = **-177.15%**. The change in the growth rate is **-6.49 percentage points**. | Same pattern, all sign-crossings or badges over 100%: GNI growth 2025 badge **-1,394.7%** (series -8.88 vs -0.59); import volume growth **-609.1%**; gross capital formation **-504.4%**; fixed investment **-474.4%**; industry value-added growth **-270.2%**; agriculture value-added growth **-255.4%**; GDP per capita growth **-244.3%** (the series itself, -3.72, matches constant-price GDP and population). Inflation page [wdi__FP.CPI.TOTL](https://iranindata.org/en/charts/wdi__FP.CPI.TOTL) shows **42.171** and badge **+29.9%**. The rate did go from 32.456 (2024) to 42.171 (2025), which is **+9.72 percentage points**, and that 42.171 matches the API. Unemployment [wdi__SL.UEM.TOTL](https://iranindata.org/en/charts/wdi__SL.UEM.TOTL) shows **8.301** and badge **+1.9%**. The rate moved from 8.146 to 8.301, which is **+0.155 percentage points**. The 8.301 matches the API. **26** live default series currently print a badge of this kind. | `latest-reading.tsx` lines 76-78 and 99-102 always compute a percent change of the series, and lines 161-162 always label an annual series "vs. prior year". No exception for a series that is already a percent, a share, or a growth rate. | For codes ending in `.ZG` or `.ZS`, and for any unit that is already a percent, print the difference in percentage points. Keep the percent-change badge for levels. |
| Wrong number | [Money supply](https://iranindata.org/en/charts/iran_monetary__liquidity_m2_monetary_base_2000_2023) | `liquidity_m2_usd_real_2015` | **253.302 million US$** in 2023 | **253.302 billion US$** (1,000 times larger). Nominal counterpart stored as 127.652 is **127.652 billion US$**. | CBI Annual Review: M2 was **63,376.8 trillion rials** at March 2023, stored correctly as **63,376,800 billion rials**. Parallel rate used by the converter for 2023 is **496,482.38** rials per dollar. 63,376,800 billion / 496,482.38 = **127.652 billion** nominal dollars. The file stores 127.6517 because the converter divides the billion-rial count as if it were a count of rials (`63376800 / 496482.38 = 127.65`). Real is that figure times CPI_2015/CPI_2023 adjusted by the 2015 rate, ratio 253.30/127.65 = 1.984, so **253.3 billion** of 2015 dollars. The chart then labels that 253.3 as million dollars. The rial level on the same page, 63,376,800 billion rials and **+31.15%**, matches the source growth of 31.1% and is not the bad number. | `build_currency_variants.py` lines 507-510 pass `liquidity_m2_billion_rials` with unit `"rials"`. `_to_rial_equivalent` (lines 315-327) only scales toman, so "billion" is dropped. `materialize_enrichment_charts.py` lines 50-51 then labels the result `"million US$"`. The same unit string is used for `monetary_base_billion_rials`, `total_million_rials`, `cost_of_dam_million_rials`, `cost_of_irrigation_million_rials`. | Pass the real scale into the converter (billion = 1e9, million = 1e6) and label the result billion US$. |
| Wrong number | [Top 1% income share](https://iranindata.org/en/charts/wid__income_share_top1) and the top 10% income and wealth pages | `sptinc999j` | **0.1658** in 2024, no percent unit | **16.58%**. Top 10% income **0.4671** is **46.71%**. Top 1% wealth **0.2561** is **25.61%**. Top 10% wealth **0.6013** is **60.13%**. | WID variable `sptinc999j` is a share on the 0 to 1 scale. The chart unit column is empty and the label is `P99p100 (sptinc999j)`, so the headline renders 0.166 with no unit. A top 1% share near 0.17% would be absurd. 16.6% is the WID magnitude. | `harmonize_wid.py` keeps the WID proportion. Nothing multiplies by 100, and `unit-format.ts` only prints `%` when the unit or label already contains "percent". | Store and label these as percent (value times 100). |
| Wrong number | Twelve national-accounts pages whose titles say "% of GDP" | first variant in file order, not the `.ZS` share | [Exports](https://iranindata.org/en/charts/wdi__NE.EXP.GNFS) opens on `NE.EXP.GNFS.KN`, **2.005e16** constant rials, badge **-0.63%**. [Industry](https://iranindata.org/en/charts/wdi__NV.IND.TOTL) opens on `NV.IND.TOTL.KD`, **1.843e11** constant 2015 US$, badge **-4.78%**. | The export share is `NE.EXP.GNFS.ZS` = **25.75%** of GDP in 2025. The industry share is `NV.IND.TOTL.ZS` = **39.64%**. The constant-price changes (-0.63% and -4.78%) are real volume changes and belong on a volume series, under a volume title. | Same default-on-a-level bug: `NE.CON.GOVT`, `NE.CON.PRVT` (opens on **1.947e11** current US$), `NE.CON.TOTL`, `NE.DAB.TOTL`, `NE.GDI.FTOT`, `NE.RSB.GNFS`, `NV.AGR.TOTL`, `NV.IND.MANF`, `NV.SRV.TOTL`, `NY.GDS.TOTL`, `NY.GNS.ICTR`. Registry order puts a level code first (`build_chart_registry.py` `wdi_root`, and `build_layer3_charts.py` lines 107-114). | `modality.ts` lines 76-83 switch to the level only when the title does **not** contain "%". These titles do contain "%", so the function returns `variants[0]`, which is a level. | If the title is a share, open on the `.ZS` variant. Keep the level as a second measure with its own title. |
| Misleading | [GDP](https://iranindata.org/en/charts/wdi__NY.GDP.MKTP) | `NY.GDP.MKTP.CD` (the default) | 2025 **362.682 billion US$**, badge **-23.7% vs. prior year** | The -23.7% is the right percent change of this series. World Bank API: 2024 **475.252 billion**, 2025 **362.682 billion**, (362.682-475.252)/475.252 = **-23.686%**. Real GDP, `NY.GDP.MKTP.KD`, went from 534.2 billion to **519.149 billion** constant 2015 US$, which is **-2.826%**, matching `NY.GDP.MKTP.KD.ZG`. Current rial GDP rose **+25.14%**. | The dollar drop is an exchange-rate move. Implied rials per dollar from LCU/USD: 2024 **452,865**, 2025 **742,604**, a **+64.0%** move in the conversion rate. 1.2514/1.640 - 1 = -23.7%. That implied rate is neither the frozen official **42,000** nor the 2025 parallel average **977,143**. Per capita current dollars, **3,924.38**, equals 362.682e9 / population 92,417,681. Real per capita **5,617.42** matches the API, and its **-3.72%** equals (1-0.02826)/(1.00928) - 1. The description says the chart adds 31 provinces. The file has no province column. Registry notes are that sentence, and `build_catalog_index.py` `derive_description` (lines 53-68) publishes it. | `modality.ts` returns the first level variant. Registry code order is CD, KD, CN, KN, so current dollars leads a page titled "GDP". `real-series.ts` lines 55-68 also append a third dollar series, current dollars deflated by US CPI-U. That is not SNA constant-price GDP. The SNA series is already in the file as KD. | Lead with `NY.GDP.MKTP.KD` and the growth rate. Keep current rials, current dollars (with the conversion-rate note), PPP, per capita, and the deflator as other measures. Drop the US-CPI variant from this page, or label it so it cannot be read as real GDP. Replace the description. |
| Misleading | [U.S. dollar](https://iranindata.org/en/charts/fx__official_vs_parallel_gap_irn) | `OFFICIAL`, `PREMIUM_PCT` | Official rate **42,000** from 2019 through 2023, then blank. 2023 premium **1,082.1%**. The line is one series from **1937 to 2026**. | Premium arithmetic is right: 2023 parallel annual mean **496,482.38**, official **42,000**, (496482-42000)/42000 = **1,082.1%**. The same check holds for 2018-2022 (112.21, 197.37, 394.77, 516.37, 636.28). The 42,000 matches World Bank `PA.NUS.FCRF` through 2023. The API is null for 2024 and 2025. | 42,000 is the old preferential rate, not the rate at which GDP is converted (2023 implied **353,510**) and not the parallel mean (**496,482**). Calling the whole 1937-2026 line "official government rate" joins three regimes: IFS parity (1937 **16.44** rials, 1945-49 **32.50**), the WDI commercial rate from 1960 (**75.75**, with **1950-1959 empty**), and the post-2018 frozen preferential rate. No 10,000-to-1 redenomination is in the file. The October 2025 law is not in force. The July 2026 print of **1,782,000** rials is old rials, equal to **178,200 toman**, which is the right unit. | `build_fx_gap_chart.py` lines 32-51 splice IFS and WDI into `OFFICIAL`. Lines 97-98 compute the premium from that splice and the annual mean of parallel prints (lines 54-76). | Split the official line at the regime breaks and label 2018-2023 as the preferential rate. Add the ETS and ICE rates as their own series. Keep the premium, and stop it when the preferential rate stops being the operative official rate. |
| Misleading | [REER](https://iranindata.org/en/charts/wdi__PX.REX) | `PX.REX.REER` | 2025 **861.83** (2010 = 100), badge **+38.24%** | The +38.24% is the right change of this WDI index. It is an official-rate real appreciation. | Parallel annual means moved from **620,822** (2024) to **977,143** (2025), **+57.4%**. CPI inflation was **+42.17%**. A bilateral real parallel rate moved about **(1.4217/1.574) - 1 = -9.7%**, the opposite direction. | The page is a straight copy of WDI `PX.REX.REER`, which for Iran uses the official rate. Nothing on the page says that. | Keep it, labeled "official-rate REER". Add a parallel-rate real bilateral index computed from the parallel series and the two CPIs, and say it is bilateral, not trade-weighted. |
| Misleading | [Budget totals](https://iranindata.org/en/charts/iranplanbudgetorg__annual_budget_law_totals), [M2](https://iranindata.org/en/charts/iran_monetary__liquidity_m2_monetary_base_2000_2023), [SCI CPI by group](https://iranindata.org/en/charts/iran_sci1399__cpi_by_coicop_group_1390_1399) | `fiscal_year_western_end`, `sh_to_gregorian` | FY1401 budget is plotted on **2022**. FY1401 M2 (the March 2023 stock of 63,376.8 trillion rials) is plotted on **2023**. SCI year 1399, index **252.6**, inflation **+36.47%**, is plotted on **2020**. | FY1401 runs 21 March 2022 to 20 March 2023. A March 2023 stock belongs on 2023. A flow for that fiscal year has to say 1401 or 2022/23, not a bare 2022 next to a March stock on 2023. SCI 1399 is March 2020 to March 2021. WDI calendar-year inflation is **30.59%** in 2020 and **43.39%** in 2021. The 36.47% is a third series (Iranian-year COICOP, 1395 = 100), not either of those. | Two functions disagree. `harmonize_cbi_annual_review.py` lines 24-25 and `harmonize_majlis_budget_laws.py` lines 33-37 use AH+622 and document the end year. `build_layer3_archival_charts.py` lines 99-106 uses AH+621 and documents the start year. The Plan and Budget file stores 1371 as 1992 and 1401 as 2022, which is AH+621, in a column named `fiscal_year_western_end`. | One convention, written on the point: Iranian year, and "ends March YYYY" for stocks. Do not join these files on the Gregorian year until that is done. |
| Misleading | [GDP](https://iranindata.org/en/charts/wdi__NY.GDP.MKTP), [GDP growth](https://iranindata.org/en/charts/wdi__NY.GDP.MKTP.KD), [Inflation](https://iranindata.org/en/charts/wdi__FP.CPI.TOTL) | descriptions | GDP: "Adds provincial-breakdown depth (31 provinces + national total)". Growth: "WDI's NY.GDP.MKTP.KD (GDP growth, annual %)". Inflation: "Central Bank of Iran-sourced annual inflation-rate series via Iran Data Portal". | The GDP file is national WDI only, codes CD, KD, CN, KN, eleven countries, no province. `NY.GDP.MKTP.KD` is the constant-price **level**. The growth rate is `NY.GDP.MKTP.KD.ZG`, and the values on that page do match the World Bank growth rate. Inflation **42.171** matches WDI `FP.CPI.TOTL.ZG`, not a labeled CBI series. | `derive_description` takes the first sentence of registry notes, and stops at the first period, so "e.g." truncates the growth note mid-phrase. The notes were written about a different enrichment than the file. A separate branch is cleaning leaked descriptions. This row is the cases where the leak assigns the number to the wrong concept or the wrong publisher. | Descriptions must name the series that is in the file: publisher, code, unit, and price basis. |
| Misleading | 77 annual level series | latest-reading badge | The badge says "vs. prior year" whenever the previous stored point is not the previous calendar year. Example: jet-fuel production by refinery, 2001 to 2006, badge **+16.2%** across five years. | A five-year change is not an annual rate. The annualized change is about **+3.0%**. | The scanner found **77** live level series whose last two Iran points are more than one year apart. Census pages (2011 to 2016) are in this set on purpose. The label is still wrong. | Label the badge with both years ("vs. 2001") and, when the gap exceeds one year, do not call it a one-year change. |
| Misleading | [Oil production](https://iranindata.org/en/charts/owid__oil_production_volume) | `oil-production-by-country` | 2025 **2,816.17**, unit empty, title "physical volume" | The source file is Our World in Data energy, `energy/oil-production-by-country.csv`, and the harmonized unit column is empty. 1974 is **3,526**. Using 11.63 MWh per tonne of oil equivalent and 7.33 barrels per tonne, 3,526 TWh is about **6.1 million barrels/day**, which is the known 1974 peak. On that factor, 2,816 TWh is about **4.9 million barrels/day** of oil energy, not 2,816 barrels and not a crude-only OPEC number. | `harmonize_owid.py` copies the value and leaves `unit` blank. The chart title calls it a physical volume. | Put **TWh** on the series. Add a barrel series from OPEC, EIA, and CBI, labeled crude or including condensate, and do not convert TWh silently into the headline. |
| Stale | [U.S. dollar](https://iranindata.org/en/charts/fx__official_vs_parallel_gap_irn) | `PARALLEL` | **1,782,000** rials on **2026/07/11** (TGJU close). Navasan on the same page ends **2026/07/14** at **1,832,400**. | On 15 December 2026 the free-market dollar was about **2,868,000** rials (AlanChand, 20:05 Tehran) to **2,877,400** (Artesh). Against 1,782,000 that is about **+61%**. The July print was the market then. It is not the latest reading on a page that says "Latest". | Daily file ends 11 July 2026. The refresh that would extend it is the other branch. | That branch. Until it lands, the page should show the observation date in the headline, which it does, and should not be read as mid-December. |
| Stale | [Bahar Azadi](https://iranindata.org/en/charts/iran_fx__gold_coin_bahar_azadi_price_daily_2013_2026), [Emami](https://iranindata.org/en/charts/iran_fx__gold_coin_emami_price_daily_2010_2026) | `*_close` | Bahar close **1,721,800,000** rials on 2026/07/11. Emami close **1,760,100,000**. | 15 December 2026: Bahar about **2,450,000,000** (AlanChand) and **2,445,050,000** (NerkhAra), about **+42%**. Emami about **2,520,000,000**, about **+43%**. | Same market-file end date as the dollar. The 2013-2026 path is in old rials: a 2013 coin near 10 million rials and a 170-fold rise tracks the rial and the ounce, so this is staleness, not a toman/rial mix-up. | Same refresh as the dollar. |
| Stale | Money, budget, prices, labour, government finance | several | WDI broad money ends **2016** (level **1.189e16** rials, growth **27.96%**). CBI M2 ends **March 2023**. Monetary-base level ends **2007** (280,000 billion rials). Budget grand total ends FY1401. SCI CPI and the labour-force table end Iranian year **1399**. WDI government revenue and expense end **2009**. | CBI publishes M2 monthly after Esfand 1401. SCI publishes the labour-force survey and CPI through 1404. Budget laws exist for 1402, 1403, 1404, and 1405. | The WDI extract and the CBI Annual Review transcription stop where those pulls stopped. The pages still present the last point as the latest reading. | New pulls, listed in the depth section. Do not extend these by splicing a different concept onto the tail. |
| Cosmetic | [Budget totals](https://iranindata.org/en/charts/iranplanbudgetorg__annual_budget_law_totals) | `revenue_rials`, `expenditure_rials` | Both are **3.6310704628e16** rials in the last year, and both real-dollar series are **2.0982e11**. They match in all **32** grand-total years. | A budget law is written to balance. The source note says "Rev=exp balanced." It is not an outturn. | The materializer plots both columns as if they were two observed series. | One line, labeled "budget law, resources = uses, not outturn". Outturn is a separate series. |
| Cosmetic | Any multi-country chart whose unit string contains "LCU" | axis unit | The axis unit becomes **IRR** for every country. | Korea's LCU is the won. The Iran headline can say rial. | `unit-format.ts` lines 39-40: "LCU means the rial" with no country test. | Say "local currency" on a multi-country chart. Say rial only for IRN. |

### Checked, and the number is the source number

These were recomputed and match. They are not issues above except where the badge or the lead series misuses them.

- Current-dollar GDP, constant-price GDP growth, CPI inflation, ILO unemployment, and population match the World Bank API vintage of 11 November 2026 for 2015-2025. Iran 2025 population **92,417,681**, growth **+0.93%**.
- Current-dollar GDP per capita equals current-dollar GDP divided by that population (**3,924.38**).
- The CPI index page, `FP.CPI.TOTL`, rises **+42.17%** in 2025, and the inflation-rate page prints **42.171**. The index badge is the right inflation rate. The rate-page badge is the bad one in the first row.
- The parallel premium formula `(parallel - official) / official` matches the stored premium in every year checked, 2018-2023.
- The dollar series is in old rials across 1937-2026. There is no silent divide by 10,000. The redenomination law is not in force.
- Gold-coin levels are internally consistent with the rial and the ounce. The failure is the July end date.

## Project map

Three layers, as `README.md` and `docs/bookkeeping.md` describe.

**Raw.** `data/raw/<source>/<dataset>/` is immutable, with a `manifest.json` per dataset. There are **129** source folders. The ones that feed the headline numbers: `worldbank-wdi`, `imf-weo`, `faostat`, Our World in Data under the OWID pull, `wid` (World Inequality Database), `imf-ifs-historical`, `cbi-iran` and the Annual Review PDFs, `fx-parallel-rate` and TGJU, Navasan via `iran_api_market_series`, OPEC, SCI yearbook extracts, Majlis budget laws, Plan and Budget Organization, Maddison, and the Pahlavi archival extracts (World Bank 1960 mission tables, FRUS, CIA). Comparators have their own national folders (BCRA, GASTAT, INE, and others).

**Collect.** `scripts/collectors/` pulls WDI, IMF WEO, FAOSTAT, OWID, and WID (`collect_wdi.py`, `collect_weo.py`, `collect_faostat.py`, `collect_owid.py`, `collect_wid.py`, orchestrated by `run_refresh.py` and `update.py`). Daily FX and gold are `scripts/collect_iran_market_daily.py`. Everything else was a one-time transcription into `data/raw`.

**Harmonize.** `scripts/harmonize/harmonize_*.py` writes tidy country-year files under `data/processed/`. `build_chart_registry.py` groups WDI codes by dropping the last segment (`NY.GDP.MKTP.CD` and `.KD` share a chart; `.KD.ZG` becomes the next chart because the code has one more segment). The chart title is the **shortest** variant label, which is how a growth rate and a level end up naming each other's pages. `build_layer3_charts.py` writes `data/charts/<id>/data.csv` in that code order. Later scripts append market rows, premiums, and computed dollar columns (`build_fx_gap_chart.py`, `integrate_market_api_sources.py`, `build_currency_variants.py`, `materialize_enrichment_charts.py`). `build_catalog_index.py` builds `catalog/CHARTS_INDEX.json`. About **1,860** of those rows are live pages. The catalog has **2,372** entries and **100** categories. Agriculture production alone is **596** charts. Macro is **77**. Prices and inflation, as a category, is **7**.

**What the site computes.** `web/src/lib/data/catalog.ts` reads the CSV and `appendRealSeries` adds a 2015-dollar variant: US CPI-U for dollar amounts, Iran CPI for rial and toman amounts (`deflate.ts`, base 2015). `payload.ts` aligns years and, when there are enough daily or monthly labels, builds a sub-year series. Jalali labels that disagree with the Gregorian year by more than one year are dropped (`payload.ts` lines 36-57), so a pure Iranian-year label such as "1399" does not become a sub-year axis. It stays on whatever Gregorian year the CSV put in the year column. The headline number and the badge are `latest-reading.tsx`, described above. FAOSTAT crop years like `2010/11` are mapped to the start year (`period.ts`).

**Currency rules the pipeline intends, from `docs/bookkeeping.md`.** Deflate in local currency, then convert at the 2015 rate. Use the official rate before 1979 and the parallel rate after, except 2002-2010 when they were unified. Never blend the two into one line. Toman = 10 rials. The M2 bug is that rule applied to a column whose name says billion and whose unit argument says rials.

## Depth gaps

What is thin, in the order an Iran desk would notice.

1. **The GDP page leads with current dollars.** Real GDP, real growth, the deflator, expenditure, and sectors exist in the repo and are not the page a reader lands on. Quarterly oil and non-oil GDP, which SCI and CBI publish, is not a series.
2. **Prices are an annual World Bank index.** No monthly CPI, no month-on-month, no point-to-point versus annual average as two labeled series, no core. CBI and SCI publish all of those. The COICOP breakdown stops in Iranian year 1399. PPI is annual and stops in 2023.
3. **Money stops in 2016 (WDI) or March 2023 (CBI annual review).** No M1 on the live money page. The monetary base has a growth rate without a level after 2007. No velocity. The dollar conversion of M2 is the 1,000-times error above. CBI's time-series database is the source.
4. **The dollar page is a July 2026 print plus a preferential rate frozen at 42,000.** Missing: ETS, ICE, and the preferential rate as three labeled official series, a premium against each, and a real parallel rate. The WDI REER is present and points the wrong way for the market.
5. **Fiscal data are budget laws that balance by construction, through FY1401, on a Gregorian year that does not match the M2 stock.** No outturn, no 1402-1405 laws, no debt stock that is current. WDI government finance ends in 2009. The Majlis Research Centre and the Plan and Budget Organization execution reports are the sources.
6. **Oil production on the site is an unlabeled energy series in terawatt-hours.** Crude and condensate in barrels per day, exports in barrels and in dollars, and the OPEC secondary-source versus official split, are not the lead. CBI oil tables and the OPEC Annual Statistical Bulletin are already partly in `data/raw` and stop short of a maintained barrel series.
7. **Labour.** The ILO model runs to 2025 and is labeled as a model. The SCI labour-force survey on the site stops in 1399, so the national unemployment rate a ministry would quote is five years behind the modeled one, and the two are not labeled as different concepts on one page.
8. **Provinces.** A few charts (non-oil GDP per capita for 1393-1397, budget-execution shares for 1397-1401). Not a regional-accounts panel. SCI provincial GDP and the census are the sources.
9. **The Iranian year is not one convention.** AH+621 and AH+622 are both described, in code comments, as the project convention. Stocks and flows for the same fiscal year land on different Gregorian years.
10. **Agriculture is the deep part of the site** (FAO production, trade, calories, producer prices, back to the 1960s, with comparators). Macro, money, fiscal, and the labour force are shallow next to it. That is the inversion of what a statistics office publishes first.

## Standard calculations plan

The rule for every family: one lead measure, named in the words of the SNA, the IMF, the World Bank, or the OECD, and the other standard measures on the same page as explicit variants. A percent change of a percent is never the badge. Iranian fiscal years stay labeled as fiscal years.

Counts:

- **14** measures can be computed from series already in the repo. Eight of those are already stored and only need to be the lead or the default. Six are not stored and have to be calculated.
- **16** measures need a source that is not in the chart layer, or whose file stops too early to be the series.

### National accounts

Lead: real GDP, constant prices, and the annual real growth rate. World Bank codes `NY.GDP.MKTP.KD` and `NY.GDP.MKTP.KD.ZG`. Both are already in the repo. 2025: level **519.149 billion** constant 2015 US$, growth **-2.826%**.

Also on that page:

| Measure | Formula | Status |
|---|---|---|
| Nominal GDP, rials | `NY.GDP.MKTP.CN`, as published | Stored. 2025 **2.693e17** rials, **+25.14%**. |
| Nominal GDP, US$ | `NY.GDP.MKTP.CD`. State the implied rate, LCU/USD. | Stored. 2025 **362.682 billion**, implied rate **742,604**. |
| Nominal GDP at the parallel rate | current LCU / annual parallel rate | **Compute now.** Inputs exist. Do not splice it into the World Bank dollar series. |
| Real GDP per capita | `NY.GDP.PCAP.KD` | Stored. 2025 **5,617.42**, **-3.72%**. Should lead the per-capita page. |
| Nominal GDP per capita, rials and US$ | `NY.GDP.PCAP.CN`, `.CD` | Stored. |
| PPP GDP per capita | `NY.GDP.PCAP.PP.KD` (constant) and `.PP.CD` (current) | Stored. 2025 constant **16,833.8** international dollars. |
| GDP deflator and deflator inflation | index `NY.GDP.DEFL.ZS`; rate `NY.GDP.DEFL.KD.ZG` = index YoY | Stored. 2025 rate **28.78%**, against CPI **42.17%**. Show both. |
| Expenditure | consumption, government, investment, exports, imports, each in constant prices, current prices, and percent of GDP | Stored as the twelve mis-titled pages above. Default each share page to `.ZS`. Real growth is the YoY of `.KD`. |
| Sector | agriculture, industry, manufacturing, services: constant-price level, real growth, percent of GDP | Stored under `NV.*`. Same default fix. |
| Growth | annual percent change of the real level, and CAGR = `(end/start)^(1/n) - 1` | Annual growth is stored. **CAGR: compute now** from any level. |
| Quarterly real GDP, oil and non-oil | as SCI publishes it, Iranian quarter labeled | **Needs SCI national accounts.** Not in the chart layer. |

Do not deflate current dollars by US CPI and call the result real GDP. `real-series.ts` does that today. SNA real GDP is local constant prices, or local constant prices converted at one base-year rate. The World Bank KD series is that second thing.

### Prices

Lead: the CPI index, and the twelve-month inflation rate. The index page already does this correctly: 2025 index change **+42.17%** equals the published rate **42.171**.

| Measure | Formula | Status |
|---|---|---|
| Annual average inflation | percent change of the annual average index. This is what WDI `FP.CPI.TOTL.ZG` is. | Stored. |
| End-of-period inflation | percent change of the last month of the year | **Needs CBI or SCI monthly CPI.** |
| Month-on-month | index_t / index_t-1 - 1 | **Needs monthly CPI.** |
| Core | CPI excluding food and energy, or the SCI core the centre actually publishes, labeled as theirs | **Needs SCI or CBI.** Not in the repo as a series. |
| Deflator inflation next to CPI | already stored, 28.78 vs 42.17 in 2025 | Surface it. Different baskets, both real. |
| COICOP groups | the 1395=100 indexes | Stored through 1399 only. Extend from later SCI yearbooks. |
| Badge on the rate | percentage points, not percent of the percent | Formula only. **Compute now.** |

### Foreign exchange

Lead: the parallel rate, rials per dollar, with the date of the print. That is already the default. The July 2026 date is the stale row above.

| Measure | Formula | Status |
|---|---|---|
| Parallel rate | market close, old rials. Toman = rial/10, shown as a unit toggle, not a second history. | Stored through 11 July 2026. |
| Official rates, separate | preferential, ETS (NIMA), ICE. Never one spliced line. | Preferential **42,000** is stored through 2023. **ETS and ICE need CBI.** |
| Premium | (market - official) / official, against each official rate, in percentage points of the rate | Formula is already right for the 42,000 rate. Recompute against ETS and ICE when those exist. |
| Real bilateral parallel rate | `(E_t / E_2015) * (CPI_US_t / CPI_US_2015) / (CPI_IR_t / CPI_IR_2015)`, or the inverse, 2015 = 100, labeled bilateral | **Compute now.** Parallel, US CPI-U, and Iran CPI are in the repo. |
| REER | trade-weighted. The WDI index stays, labeled official-rate. | A market-weighted REER **needs trade weights** (IMF IFS or a published basket). Do not invent weights. |
| Redenomination | when the 10,000-to-1 law takes effect, start a new unit and keep the old series. Do not divide history. | Not in force. Nothing to compute. |

### Fiscal

Lead: general-government revenue, expense, and the balance, each in percent of GDP, with the rial level beside it.

| Measure | Formula | Status |
|---|---|---|
| Percent of GDP | rial flow / `NY.GDP.MKTP.CN` of the same year definition | **Compute now** for the years both exist, after the AH+621 / AH+622 fix. |
| Real rials | nominal rials * CPI_2015 / CPI_t | **Compute now.** CPI is in `deflators_annual.json`. |
| Real dollars | real rials / 2015 parallel (or 2015 official, labeled) | The budget file already has a real-dollar column. Relabel it with the rate used. It is a law total, not an outturn. |
| Outturn versus law | separate series | Law is stored through FY1401 and balances by identity. **Outturn needs the Treasury and the Plan and Budget execution reports.** Laws for 1402-1405 need the Majlis texts. |
| Debt | gross debt, domestic and external, percent of GDP | External debt exists as WDI `DT.*`. Domestic debt to CBI stops in 2016. **Needs CBI and the Majlis Research Centre.** |

### Money

Lead: M2 growth, percent, and the M2 level in rials. The rial level and the 31.1% growth for March 2023 are right. The dollar level is the 1,000-times error.

| Measure | Formula | Status |
|---|---|---|
| M2 in dollars, correct scale | (billion rials * 1e9) / parallel rate | **Compute now** from the stored billion-rial column. 2023 nominal **127.65 billion**, real **253.3 billion** of 2015 dollars. |
| M2, percent of GDP | M2 rials / GDP rials, same year-end convention | **Compute now** on the overlap. |
| Velocity | GDP rials / M2 rials | **Compute now** on the overlap. |
| M1, base, credit to government, credit to private sector | as CBI defines them | Base level stops in 2007. Private credit exists as WDI and stops early. **M1 and a current base need the CBI time series.** |
| After March 2023 | monthly | **Needs CBI.** |

### Labour

Lead: the national unemployment rate from the SCI labour-force survey, percent of the labour force, with the ILO model as a second labeled line. Do not average them.

| Measure | Formula | Status |
|---|---|---|
| Unemployment, participation, employment | SCI rates, by sex and by urban/rural. Badge in percentage points. | Stored through 1399. 1399 national unemployment **9.6%**, plotted on 2020. ILO 2025 is **8.301%**. **Needs the survey through the latest quarter.** |
| Youth, education, underemployment | the survey's own rates | Partly stored through 1399. |
| Per person | already how these rates are defined | No new population divide. |

### Trade and oil

Lead for oil: crude production in million barrels per day, with exports in barrels and in dollars beside it. The OWID series stays as an energy series, unit TWh.

| Measure | Formula | Status |
|---|---|---|
| Oil energy | the OWID number, unit TWh | Stored. 2025 **2,816 TWh**. Label it. A barrel translation uses a stated factor and is not the crude series. |
| Crude and condensate, barrels | OPEC secondary sources, EIA, CBI, each labeled | **Needs those sources as a maintained series.** Fragments exist (IMF Article IV projections, a 2020-2024 heavy-crude price). |
| Export value, oil and non-oil | CBI balance of payments, million dollars, and percent of GDP | Stored through 2023: oil exports **55,410** million, non-oil **42,246**, total **97,656**. Percent of GDP: **compute now** as value / current-dollar GDP. |
| Real export volume | `NE.EXP.GNFS.KD` YoY | Stored. 2025 **-0.63%**. This should be the volume line. The share **25.75%** should be the share line. |
| Terms of trade | export price index / import price index | A WDI terms-of-trade code may be in the bulk extract. If the chart is absent or empty, **needs UNCTAD or IMF.** |

### Social, demographic, health, education

Lead: the rate the agency publishes (per 1,000, per 100,000, or a percent), and a per-capita level only when the concept is a level.

WDI already has population (**92.42 million** in 2025), age structure, fertility and mortality, education stocks, and health coverage. Those pages should keep the published rate as the lead. Per-capita money figures (health spending per person, education spending per person) are GDP-style: real and nominal, and the real one leads. **Compute now** where a rial or dollar total and `SP.POP.TOTL` are both in the file: per capita = total / population of that year.

Provincial population and vital registration as a maintained panel **need SCI**. The census extracts in the repo are snapshots.

### Agriculture, industry, poverty, debt, the rest

FAOSTAT is already close to the standard set. Production leads where the title says production (`modality.ts` does this). Keep area, yield, trade quantity, and food supply per person as the other measures. Producer prices need a real rial variant: **compute now** as price * CPI_2015 / CPI_t where the unit is rials.

Industry value added follows the sector row in national accounts. Physical output (vehicles, steel, cement, refinery products) stays in physical units. Several of those series are the gap-year badge problem. No new formula.

Poverty: World Bank $3.00-a-day and the Gini are stored and should stay in percent. Household budget survey (HEIS) expenditure and the Gini from SCI **need a current HEIS file**. The repo has a short academic extract for 2023-2025, not the survey.

Inequality: WID shares, times 100, as above. **Compute now.**

External debt: WDI debt stocks and debt service are stored. The badge on a percent-of-exports series is the percentage-point fix. No new source for the World Bank debt series. A comparable CBI external-debt series **needs CBI**.

Banking, interest rates, insurance, military spending, governance indicators, and the environment pages are World Bank or specialist series that already are rates or indexes. The work there is the badge, the unit, and the end date, not a new formula.

### Order of work

The fourteen that do not need a new download, first:

1. Real GDP and real growth lead the GDP page.
2. Percentage-point badges on every rate.
3. Share pages open on the share.
4. WID shares in percent.
5. M2 dollars at the billion scale.
6. Parallel-rate dollar GDP, as its own series.
7. Bilateral real parallel rate.
8. M2/GDP and velocity.
9. Budget and other rial flows as percent of GDP, after one fiscal-year rule.
10. CAGR available on every level.
11. Oil page labeled TWh.
12. Expenditure and sector real growth surfaced next to the shares.
13. Per-capita levels where a total and population already exist.
14. Real rial producer prices.

The sixteen that need a source: monthly and core CPI, end-of-period CPI, M1, M2 after March 2023, quarterly oil and non-oil GDP, provincial GDP, budget laws after 1401 plus outturn, ETS and ICE rates, crude barrels, a trade-weighted market REER, the labour-force survey after 1399, monthly PPI, terms of trade if the extract does not already contain it, a current domestic debt stock, and a current HEIS. CBI, the Statistical Centre, and the Majlis Research Centre are the three Iranian sources. IMF IFS and the World Bank codes named above cover the rest.
