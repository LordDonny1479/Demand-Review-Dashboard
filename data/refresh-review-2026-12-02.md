# December 2 Demand Review Refresh

## Scope

- Refreshed the 2025 and 2026 promo periods from the December 2 scheduled email reports.
- Refreshed 2027 from Downloads/2027 promoexport 12-2.xlsx, dated December 2 with Calendar Year 2027 and shipment dates present.
- User confirmed November 13 as the frozen MoM baseline for both dashboards.
- Only the two November 13 baselines remain active historical inputs; October 2 and November 9 are not used in the December datasets.
- Kept the existing display recipes, product/market mappings, status filters, inclusive-day monthly allocation, inventory logic, retailer visibility and exclusions.
- The 2027 source contains 5,007 nonempty rebate rows: 3,771 promotional-fund rows and 1,236 other-fund rows. Other funds are explicitly excluded to retain the existing promotional-fund-only methodology.

## Control Totals

Regular dashboard scope excludes Amazon, Costco and Canada. Amazon and Costco retain their separate tabs and Non-Mulo views. Values below are whole cases, with displays blended.

| Dashboard | YoY base | YoY current | YoY change | November MoM baseline | December current | MoM change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 2026 | 1,491,295 | 1,382,513 | -108,782 | 1,394,655 | 1,382,513 | -12,142 |
| 2027 | 1,382,513 | 1,395,483 | +12,970 | 1,343,655 | 1,395,483 | +51,828 |

With displays separate, 2026 YoY is 1,171,262 to 1,089,939; its MoM baseline is 1,104,575. 2027 YoY is 1,089,939 to 1,072,952; its MoM baseline is 1,044,600.

## Reconciliation

- Both independent raw-to-dashboard audits passed with no errors: 2,209,402 checks for 2026 and 2,186,031 for 2027.
- The November baselines matched across 23,034 vectors for 2026 and 21,996 for 2027, including monthly and annual sales, promo, segment/MPG and inventory values in both display modes.
- The refreshed 2026 data matched the 2027 YoY base across 33,880 vectors.
- All raw rows were accounted for as included or explicitly excluded; no unmapped retailer exceptions or unconverted displays remained.
- Existing unallocatable TDL CAN category-level product rows remain excluded: five in current 2025, three in current 2026 and one in current 2027. No SKU or case-pack allocation was guessed.
- Existing display-conversion components remained unchanged (74 checked in 2026, 59 in 2027); no new conversion components appeared relative to the prior combined conversion lists.
- Spot checks covered Walmart, Canadian Tire, Amazon and Costco for both comparisons and reconciled to the raw lines and calendar-month allocations.
- The November Fed Coop loaded-soup promo 000JKE4R6 is absent from the new report. Its 76 displays / 1,824 blended cases remain only in the November MoM baseline, not the December current data.
- All 14 Python tests and the Node dashboard regression tests passed. Browser checks passed at 1600px and 390px for totals, promo drilldowns, display modes, month filters, visibility, inventory tables, retailer YoY/MoM toggles, navigation and sticky headers, without page errors.
- The separate 2027 Total Forecast payload is byte-for-byte unchanged: SHA-256 2ffa312c413e62f829262e6d24f5cc460031e2baa3292f9ba7471ad5d3aed1e8. Its forecast sources and approved innovation mappings were not refreshed. Only its promo-build guard hashes were advanced to the authorized December promo snapshots.

## Evidence

- Source hashes, origins and scope: data/refresh-source-manifest-2026-12-02.json.
- Machine audits: data/refresh-audit-2026-12-02.json and data/2027/refresh-audit-2026-12-02.json.
- Row-level sales, inventory and exclusion CSVs: data/ and data/2027/.
- Local before/after HTML archives and browser screenshots: outputs/december-refresh-2026-12-02/. Embedded archive data was checked against the corresponding saved payloads.

Raw workbooks and audit evidence are retained in source control, not exposed as public website assets.
