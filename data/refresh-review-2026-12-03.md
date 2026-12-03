# December 3 Demand Review Refresh

## Sources and Scope

- Current 2025 and 2026: December 3 scheduled Outlook reports from TLSProduction.
- Current 2027: Downloads/2027promo pull 12-3.xlsx, dated December 3 with Calendar Year 2027 and shipment dates present.
- MoM: both November 13 baseline workbooks and their values are unchanged, as requested. December 2 is not used as the baseline or current data.
- Preserved promotional-fund-only scope, product-level Fcst Inc Cases, approved DRP recipes and mappings, status filters, positive-volume rule, inclusive execution-day allocation, inventory build/burn, retailer visibility and exclusions.
- All three new reports are already restricted to TDL PROMOTIONAL FUND. The 2027 report has 3,768 nonempty rebate rows.

## Blended Control Totals

Regular rollups exclude Amazon, Costco and Canada. Amazon and Costco retain their own views.

| Dashboard | YoY base | Current | YoY change | Frozen November baseline | MoM change |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2026 | 1,491,295 | 1,366,173 | -125,122 | 1,394,655 | -28,482 |
| 2027 | 1,366,173 | 1,396,093 | +29,920 | 1,343,655 | +52,438 |

With displays separate, current totals are 1,073,599 (2026) and 1,073,562 (2027). November separate-mode baselines remain 1,104,575 and 1,044,600, respectively.

## Audit Results

- Independent audits passed with zero errors: 2,201,514 checks for 2026 and 2,195,650 for 2027.
- Frozen November sales, promo, group/MPG and inventory values matched across 10,926 baseline vectors for 2026 and 11,722 for 2027, in both display modes.
- The refreshed 2026 data matched the 2027 YoY base across 34,000 vectors.
- All raw rows were accounted for as included or explicitly excluded. All included display products converted, and there were no unmapped-retailer exceptions.
- The existing unallocatable TDL CAN category-level product lines remain excluded: five in current 2025, three in current 2026 and one in current 2027. No new allocation or mapping was guessed.
- Existing display components remained unchanged (74 checked in 2026, 60 in 2027). No new conversion components appeared versus the prior payloads.
- Source hashes, report years/dates, product-level quantity fields, inclusive-day allocations, inventory lifecycle balance, hierarchy totals, promo parents and separate Amazon/Costco views reconciled.
- Raw-based retailer spot checks covered Walmart, Canadian Tire, Amazon and Costco for both comparisons.
- All 14 Python tests and Node regression tests passed. Browser checks passed at 1600px and 390px for totals, drilldowns, display modes, quarter/range filters, Hide 0s, inventory, retailer YoY/MoM, sticky headers and navigation, without page errors.
- The separate 2027 Total Forecast payload is byte-for-byte unchanged (SHA-256 2ffa312c413e62f829262e6d24f5cc460031e2baa3292f9ba7471ad5d3aed1e8). Its forecast sources and innovation mappings were not updated; only the promo-build guard hashes advanced.
- Local before/after HTML archives were generated and their embedded data verified against the matching saved payloads.

## Evidence

Source provenance: data/refresh-source-manifest-2026-12-03.json.
Machine audits: data/refresh-audit-2026-12-03.json and data/2027/refresh-audit-2026-12-03.json.
Row-level detail, inventory and exclusions: data/ and data/2027/ CSVs.
Local archives and screenshots: outputs/december-refresh-2026-12-03/.
Raw Excel and audit CSVs remain in source control, not in website assets.
