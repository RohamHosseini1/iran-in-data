# Duplicate audit

Every live page was hashed. A series is the points `(country, year, value)` for one variant. Two series are the same when the hash matches, the source matches, and the unit matches. The same indicator code with different numbers is not a duplicate. A World Bank series and an IMF series that disagree are both kept.

- Pages checked: 1,866
- Series checked: 8,627
- Exact cross-page matches: 76 groups
- Exact copies inside one page: 24 groups
- Same code, different numbers (not merged): 70 groups, almost all FAO element codes reused for different commodities

## Pages redirected

The canonical page already holds every row. The old file stays on disk. The URL redirects.

| Old URL | Canonical URL | Why |
|---|---|---|
| `/en/charts/faostat__Aquatic Products, Other__trade` | `/en/charts/faostat__Aquatic Plants__trade` | All four trade series match. |
| `/en/charts/faostat__Treenuts__trade` | `/en/charts/faostat__Nuts and products__trade` | All four trade series match. |
| `/en/charts/faostat__Offals__trade` | `/en/charts/faostat__Offals, Edible__trade` | All four trade series match. |
| `/en/charts/faostat__Peas, dry__production__area_harvested` | `/en/charts/faostat__Peas, dry__production` | Extract of the parent. The parent has area, yield and production. |
| `/en/charts/faostat__Peas, dry__production__yield` | `/en/charts/faostat__Peas, dry__production` | Extract of the parent. |
| `/en/charts/faostat__Peas, dry__production__production` | `/en/charts/faostat__Peas, dry__production` | Extract of the parent. |

Persian URLs are the same paths under `/fa/charts/`. That is 12 redirects.

`iran_fx__usd_irr_parallel_rate_daily_2011_2026` was already redirected to `fx__official_vs_parallel_gap_irn`. `llms.txt` and the homepage now point at the live page.

## Copied series removed from a second page

The page URL stays. Only the copied variant was removed, after checking the canonical page has the same points.

| Page that lost the copy | Canonical page | Series |
|---|---|---|
| Buffalo fat, buffalo offal, buffalo hides | Meat of buffalo | Animals slaughtered |
| Cattle fat, cattle offal, cattle hides | Meat of cattle | Animals slaughtered |
| Goat offal, goat hides | Meat of goat | Animals slaughtered |
| Pig fat, pig offal | Meat of pig | Animals slaughtered |
| Sheep fat, sheep offal, sheep hides | Meat of sheep | Animals slaughtered |
| Camel fat, camel offal | Meat of camel | Animals slaughtered |
| Insurance direct premium, 1379–1384 | Insurance earned premium and incurred loss, 1379–1391 | World Bank GFDD.DI.09, DI.10, DI.11 |

Each product page still has its own production series. The insurance page still has direct premium and the growth rate.

## Kept, and labelled as the same series

FAO producer price in LCU and SLC is the same Iran series under two FAO names. Both stay. The dropdown says they are the same series. They are not identical for every country, so the rows were not dropped.

## Questions, not merged

- Aquatic plants and "aquatic products, other" consumption: three series match and the historic calorie series does not (52 of 499 points). Trade was identical and was merged. Consumption was not.
- Nuts versus treenuts consumption, and offals versus edible offals consumption: the current series match and the historic calorie series does not. Trade was merged. Consumption was not.
- Infant food versus miscellaneous: one historic series matches and the others do not. Different items.
- Pahlavi commodity pages repeat a series that also sits on the combined page. That copy was requested. Not redirected.
- Provincial pages that share one province's numbers (capital expenditure and insurance claims, industrial value and workshop count). One slice matches. The indicators are different. Not merged.
- Budget resources and budget uses are equal by the accounting identity. Both stay.
- WID `999` and `992` codes currently match on the top 1% and top 10% pages. They are different series codes. Both stay.
- Remittance inflows and outflows for the world aggregate match. The labels name opposite flows. Left in place.
- A few USGS comparator minerals share a value hash. The labels name different minerals. Likely a parse collision. Not deleted.
- Peru's real GDP growth and CPI inflation match for four years on a comparator page. Too short, and the labels disagree. Left in place.
- Saudi national-account totals that also appear inside the sector detail, and the USSR GNP total that heads both the end-use page and the sector page. Each breakdown needs its total. Left on both, not redirected.
- FAO element codes (`Import quantity`, `Production`, `Area harvested`) are reused for every commodity. The numbers differ. Those are not duplicates.
