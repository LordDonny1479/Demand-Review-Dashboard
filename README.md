# Demand Review Dashboard

Sites dashboard for reviewing Tim Hortons CPG promotional forecast incremental
cases for two dashboard years. The 2026 dashboard compares 2026 against 2025
and the December 3 pull against November 13. The 2027 dashboard compares the
latest 2027 pull against the latest 2026 pull; its MoM views also compare
December 3 against the unchanged November 13 pull previously published in the site.
The top-right year selector switches between `/` (2026) and `/2027`.

## 2027 Total Forecast

The adjacent `2027 Total Forecast` button opens `/2027/total-forecast`.
This separate all-Canada comparison includes Amazon and Costco. It does not
refresh or alter the promotional YoY/MoM datasets or their retailer exclusions.

- Exceedra: Jan-Dec 2027 `Sales Fcst DU` from the SKU breakout in `ExcelExport0.xlsx`.
  MPG parent rows are controls only, never added to their SKU detail.
- Demand Review: Canada rows from `Forecast!AL:AW` in `TDL SKU Mix_Case Comp_2027.xlsx`.
  `AX` is checked against the twelve months, not added again. Negative adjustments
  are retained. This source is already blended into regular cases.
- Exceedra displays use the existing approved SKU-specific conversions. There
  is no separate-display mode for this view, at the user's request.
- Delta is Demand Review less Exceedra. Monthly columns, quarter/range controls,
  zero filtering, and group/MPG expansion follow the existing table format.
- Fifteen Budget TLS innovation SKUs (146,343.194487 cases) use the approved
  classifications in `data/total-forecast/innovation-mappings.json` (November 19).
  Matcha is reported under Hot Tea / Instant Matcha 6/320GR as approved, despite
  its 350g source description. Existing occurrences of that MPG move to Hot Tea
  on both sides of this comparison only. All source cases remain unchanged.
  The 4,000 cases from the GBR/ORG12ct/FVC10ct display remain in a separate
  pending-allocation section and are included in full totals.

The original Exceedra workbook and the Canada case forecast snapshot are stored
in `data/total-forecast/raw/`. The full SKU Mix workbook is archived locally in
`outputs/total-forecast-2026-11-15/sources/`; only the relevant Canada forecast
fields are copied into Git, not its unrelated financial and historical sheets.
The source manifest records both original hashes and the snapshot hash.

```bash
python scripts/build_total_forecast_data.py
python scripts/audit_total_forecast.py --sku-mix "outputs/total-forecast-2026-11-15/sources/TDL SKU Mix_Case Comp_2027.xlsx"
python -m unittest discover -s tests -p "test*.py"
node scripts/export_standalone.mjs --view total-forecast --data public/data/total-forecast-2027.json --output outputs/total-forecast-2026-11-15/archives/Total_Forecast_2027.html
```

For a new SKU Mix source, run the builder with `--capture-demand <workbook>`
after updating the pinned Exceedra file and reviewing new mapping exceptions.
The original promo payload hashes must remain unchanged for this comparison build.

The dashboard is built from embedded generated data. There is no upload control
in the site.

In the all-retailer Product Group views, product groups expand into MPGs and
MPGs expand into selected major-retailer rows sorted by full-year delta/change.
Retailer rows then expand into promo IDs read from the named `Promo ID` column.
In the all-retailer Retailer views, each retailer expands into product
group, MPG, and promo ID. Retailer-specific tabs include a YoY/MoM selector and
expand from product group to MPG to promo ID. All drilldown values switch with
the display blending toggle.

The By Retailer and By Product Group YoY/MoM tabs also include a second table
for net inventory build and burn. It uses the same hierarchy, promo drilldowns,
month range, quarter, zero filtering, and display treatment as the forecast
volume table above it.

## Source data

Raw workbooks are stored in `data/raw`:

- `DR 2025 - 2026-12-03 (EXCEXP_TLS_000JN3HCY).xlsx` from the December 3 scheduled Outlook report
- `DR 2026 - 2026-12-03 (EXCEXP_TLS_000JN3HCO).xlsx` from the December 3 scheduled Outlook report, also used as the 2027 YoY baseline
- `DR 2027 - 2026-12-03 (2027promo pull 12-3).xlsx` from Downloads, including shipment dates, for the current 2027 pull
- `DR 2026 - 2026-11-13 (EXCEXP_TLS_000JM9O15).xlsx` preserved unchanged as the 2026 MoM baseline
- `DR 2027 - 2026-11-13 (ExcelExport0).xlsx` preserved unchanged as the 2027 MoM baseline
- `Product List 20260629 (2).xlsx`
- `Market List.xlsx`

Approved market alias: `CG-LCL` maps to `Loblaw`. This retains the two promotions
that moved from `NA-LOBLAWS` to `CG-LCL` in the October pull. Original reports
and the market mapping workbook remain unchanged.

Promo `000JLNZBT` is explicitly excluded from every year, comparison, display mode,
inventory table and promo drilldown at the user's request. Other Jean Coutu promos
remain included. The supplied raw workbooks are preserved unchanged; excluded rows
and their reasons remain in the audit CSVs.

`data/refresh-source-manifest-2026-12-03.json` records the original source hashes,
email report names and receipt dates, and both frozen baseline hashes. It
does not contain signed download links or email credentials.

Only rows whose `Fund Name` is `TDL PROMOTIONAL FUND` are included, preserving
the prior promo-only scope. The December 3 reports are all promotional-fund-only.
Current source Criteria dates/years and required fund columns are validated before
building. Older archived workbooks are not used except the two approved MoM baselines.
The separate 2027 Total Forecast data is unchanged by this promo refresh.

Generated dashboard data is written to:

- `app/data/promo-yoy-data.js` for the website data URL helper
- `public/data/promo-dashboard-data.json` for the embedded static site payload
- `data/promo-yoy-dashboard.json` for the table payload
- `data/promo-yoy-detail.csv` for row-level audit detail
- `data/promo-mom-dashboard.json` for the month-over-month table payload
- `data/promo-mom-detail.csv` for month-over-month row-level audit detail
- `data/promo-yoy-inventory-detail.csv` for YoY inventory build/burn audit detail
- `data/promo-mom-inventory-detail.csv` for MoM inventory build/burn audit detail
- `data/display-conversion-audit.csv` for DRP/display conversion checks
- `data/promo-yoy-excluded-rows.csv` for rows excluded by methodology
- `data/promo-mom-excluded-rows.csv` for MoM rows excluded by methodology
- `data/dashboard-summary.json` for transformation totals

The 2027 equivalents are stored in `data/2027/`, and its browser payload is
`public/data/promo-dashboard-data-2027.json`. Both dashboard years use the same
2026-derived regular-case denominators, keeping 2026 volume identical across pages.

## Methodology

Run:

```bash
python scripts/build_dashboard_data.py
```

The builder:

- uses product-level `Fcst Inc Cases`;
- keeps only rows where `Fcst Inc Cases > 0`;
- includes 2025 rows with `Closed` or `Committed` promo status;
- includes 2026 and 2027 rows with `Closed`, `Planned`, or `Committed` promo status;
- compares YoY as the dashboard year less the preceding year and 2026 MoM as November less October;
- compares 2027 MoM as the November 13 pull less the November 9 pull, using the actual pull dates in table headings and summary tiles;
- reads fields by header name, using the last `Fcst Inc Cases` column where the older layout repeats the label; it does not use `Fcst Inc` (sales value) or add overlapping cases;
- uses `Execution Start` through `Execution End`;
- pro-rates cases into calendar months by inclusive execution days;
- treats inventory build as positive cases prorated from `TLS Ship Start`
  through `Execution Start`, inclusive;
- treats inventory burn as the same volume in negative cases prorated from
  `Execution Start` through `Execution End`, inclusive;
- assigns the full build to the `TLS Ship Start` month when a source row has
  ship start after execution start;
- maps products through the product list and combines flavours at MPG pack-size
  level;
- maps retailer/customer names through `Market List.xlsx` and renders active
  mapped retailers from the current demand workbook;
- carries the named `Promo ID` field into reconciled drilldowns, regardless of column position;
- excludes Amazon and Costco from all-retailer rollup tabs, product-group
  rollup totals, and top-line rollup statistics, while keeping their individual
  retailer tabs intact;
- limits product-group retailer drilldowns to selected major retailers while
  keeping product-group and MPG totals at the full rollup scope;
- retains material category-level rows without pack-size detail as transparent
  `Unspecified` MPG rows rather than dropping their volume;
- generates two display modes:
  - blended mode converts display, DRP, and PDQ pack sizes into equivalent
    regular cases and blends them into the regular MPG;
  - separate mode keeps display rows on their display MPG and counts each
    display/DRP as 1 case;
- writes a display-conversion audit showing converted and unconverted display
  products.

Approved November addition: `TDSHLS-288/540` is a loaded-soup DRP, converting
288 cans / 12 cans per case = 24 cases per DRP into `Loaded Soups 12/540ml`.
The November Fed Coop promo's 76 DRPs contributed 1,824 blended cases and
76 display cases when displays were separate. That promo is absent from the
December report and remains only in the frozen November MoM baseline.
Existing conversion rules are unchanged.

## Refresh Validation

```bash
node tests/transform.test.js
python -m unittest discover -s tests -p test_builder.py
python scripts/audit_dashboard_refresh.py --year 2026 --before outputs/december-refresh-2026-12-03/dashboard-2026-before.json --before-comparison mom --before-period base --prior-conversions outputs/december-refresh-2026-12-03/conversions-2026-before.csv --source-manifest data/refresh-source-manifest-2026-12-03.json --output data/refresh-audit-2026-12-03.json
python scripts/audit_dashboard_refresh.py --year 2027 --before outputs/december-refresh-2026-12-03/dashboard-2027-before.json --before-comparison mom --before-period base --current-2026 public/data/promo-dashboard-data.json --prior-conversions outputs/december-refresh-2026-12-03/conversions-2027-before.csv --source-manifest data/refresh-source-manifest-2026-12-03.json --output data/2027/refresh-audit-2026-12-03.json
```

The audits independently reconcile source filters, quantities, conversion components,
execution-day allocation, inventory lifecycle balance, all hierarchy totals and promo
parents, preserved baseline vectors, and original workbook hashes.

Rows that cannot be mapped to a supplied retailer, have no positive incremental
cases, fail the status filter, or cannot map to an MPG are preserved in the
excluded-row CSV for the relevant comparison.

## Run locally

Install dependencies and start the Sites dev server:

```bash
pnpm install
pnpm dev
```

## Test

```bash
pnpm test
pnpm build
```
