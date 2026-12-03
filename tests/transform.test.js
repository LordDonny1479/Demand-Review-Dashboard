import assert from "node:assert/strict";
import fs from "node:fs";

const read = (file) => JSON.parse(fs.readFileSync(file, "utf8"));
const datasets = [read("public/data/promo-dashboard-data.json"), read("public/data/promo-dashboard-data-2027.json")];
const expected = {
  2026: { yoy: { blended: [1491295, 1366173], separate: [1171262, 1073599] }, mom: { blended: [1394655, 1366173], separate: [1104575, 1073599] } },
  2027: { yoy: { blended: [1366173, 1396093], separate: [1073599, 1073562] }, mom: { blended: [1343655, 1396093], separate: [1044600, 1073562] } },
};
const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
const key = (...parts) => parts.join("\u001f");

function verifyDisplays(rows, mode) {
  const roots = rows.filter((r) => r.is_group && !r.is_total);
  if (mode === "blended") {
    assert.ok(roots.every((r) => !r.is_display_group && !r.display_section_start));
    return;
  }
  const first = roots.findIndex((r) => r.is_display_group);
  if (first < 0) return;
  assert.ok(roots.slice(first).every((r) => r.is_display_group));
  assert.ok(roots[first].display_section_start);
  assert.equal(roots.filter((r) => r.display_section_start).length, 1);
}

function verifySortedRetailers(rows) {
  for (let index = 0; index < rows.length; index++) {
    const parent = rows[index];
    if (!parent.has_children) continue;
    const children = [];
    for (const child of rows.slice(index + 1)) {
      if (child.depth <= parent.depth || child.is_total) break;
      if (child.is_retailer && child.depth === parent.depth + 1) children.push(child);
    }
    for (let n = 1; n < children.length; n++) {
      assert.ok(children[n - 1].fy26 - children[n - 1].fy25 >= children[n].fy26 - children[n].fy25);
    }
  }
}

function verifyPromoParents(data, inventory = false) {
  const totals = new Map();
  for (const promo of data.promo_rows) {
    assert.ok(promo.is_promo && promo.promo_id);
    const k = key(promo.banner, promo.product_group, promo.mpg);
    if (!totals.has(k)) totals.set(k, { m25: Array(12).fill(0), m26: Array(12).fill(0), fy25: 0, fy26: 0 });
    const target = totals.get(k);
    for (const field of ["m25", "m26"]) promo[field].forEach((v, i) => { target[field][i] += v; });
    for (const field of ["fy25", "fy26"]) target[field] += promo[field];
    if (inventory) assert.equal(promo.fy25, 0), assert.equal(promo.fy26, 0);
  }
  let banner, group;
  for (const row of data.rollup_ret) {
    if (row.is_retailer && row.depth === 0) banner = row.label;
    if (row.is_group) group = row.label;
    if (!row.is_mpg) continue;
    const total = totals.get(key(banner, group, row.label));
    assert.ok(total, `Missing promo parent ${banner}/${group}/${row.label}`);
    for (const field of ["m25", "m26", "fy25", "fy26"]) assert.deepEqual(total[field], row[field]);
  }
}

for (const { META, MONTHS, RAW } of datasets) {
  const year = META.dashboard_year;
  assert.deepEqual(MONTHS, months);
  assert.equal(META.refresh_month, "December");
  assert.equal(META.refresh_date, "2026-12-03");
  assert.deepEqual(META.methodology.fund_filter, ["TDL PROMOTIONAL FUND"]);
  assert.equal(META.methodology.volume_source, "Product-level Fcst Inc Cases");
  assert.equal(META.unconverted_display_products, 0);
  assert.deepEqual(META.methodology.market_overrides, { "CG-LCL": "Loblaw" });
  assert.deepEqual(META.methodology.rollup_excluded_banners, ["Amazon", "Costco"]);
  assert.deepEqual(META.methodology.excluded_promo_ids, ["000JLNZBT"]);
  assert.ok(!RAW.all_banner_order.includes("Canada"));
  assert.ok(RAW.banner_order.includes("Amazon") && RAW.banner_order.includes("Costco"));
  assert.equal(RAW.default_mode, "blended");
  assert.deepEqual(RAW.comparisons.yoy.period_labels.base, `${year - 1}`);
  assert.deepEqual(RAW.comparisons.yoy.period_labels.comparison, `${year}`);

  for (const [comparisonKey, expectedModes] of Object.entries(expected[year])) {
    const comparison = RAW.comparisons[comparisonKey];
    assert.equal(comparison.available, true);
    for (const [mode, [base, current]] of Object.entries(expectedModes)) {
      const data = comparison.modes[mode];
      assert.ok(data.promo_rows.every((r) => r.promo_id !== "000JLNZBT"));
      assert.ok(data.inventory.promo_rows.every((r) => r.promo_id !== "000JLNZBT"));
      assert.ok(data.retailer_totals.some((r) => r.label === "Jean Coutu" && r.fy26 > 0));
      assert.equal(data.stats.fy25, base);
      assert.equal(data.stats.fy26, current);
      assert.equal(data.stats.delta, current - base);
      for (const table of ["rollup_ret", "rollup_grp", "rollup_segment"]) {
        const total = data[table].find((r) => r.is_total);
        assert.equal(total.fy25, base);
        assert.equal(total.fy26, current);
        assert.ok(data[table].every((r) => !["Amazon", "Costco", "Canada"].includes(r.label)));
        const inventory = data.inventory[table].find((r) => r.is_total);
        assert.equal(inventory.fy25, 0);
        assert.equal(inventory.fy26, 0);
      }
      assert.ok(data.rollup_ret.some((r) => r.is_group && r.depth === 1 && r.has_children));
      assert.ok(data.rollup_ret.some((r) => r.is_mpg && r.depth === 2 && r.has_children));
      assert.ok(data.rollup_segment.every((r) => !r.is_mpg));
      assert.ok(data.retailer_totals.find((r) => r.label === "Amazon"));
      assert.ok(data.retailer_totals.find((r) => r.label === "Costco"));
      assert.equal(data.retailers.Canada, undefined);
      assert.deepEqual(data.inventory.visible_retailer_banners, data.visible_retailer_banners);
      for (const table of ["rollup_grp", "rollup_segment"]) {
        for (const r of data[table].filter((r) => r.is_retailer)) assert.ok(data.visible_retailer_banners.includes(r.label));
        verifyDisplays(data[table], mode);
        verifyDisplays(data.inventory[table], mode);
        verifySortedRetailers(data[table]);
      }
      for (const rows of Object.values(data.retailers)) verifyDisplays(rows, mode);
      verifyPromoParents(data);
      verifyPromoParents(data.inventory, true);
      const special = data.non_mulo;
      assert.deepEqual(special.visible_retailer_banners, ["Amazon", "Costco"]);
      for (const table of ["rollup_ret", "rollup_grp", "rollup_segment"]) {
        assert.ok(special[table].filter((r) => r.is_retailer).every((r) => ["Amazon", "Costco"].includes(r.label)));
      }
    }
  }
}

const [current, next] = datasets;
assert.equal(current.RAW.comparisons.mom.period_labels.base, "November");
assert.equal(current.RAW.comparisons.mom.period_labels.comparison, "December");
assert.equal(next.RAW.comparisons.mom.available, true);
assert.equal(next.RAW.comparisons.mom.period_labels.base, "November");
assert.equal(next.RAW.comparisons.mom.period_labels.comparison, "December");
for (const mode of ["blended", "separate"]) {
  const a = current.RAW.comparisons.yoy.modes[mode];
  const b = next.RAW.comparisons.yoy.modes[mode];
  assert.equal(a.stats.fy26, b.stats.fy25);
  assert.equal(current.RAW.comparisons.mom.modes[mode].stats.fy26, a.stats.fy26);
  assert.equal(next.RAW.comparisons.mom.modes[mode].stats.fy26, b.stats.fy26);
  for (const row of b.retailer_totals) {
    const mom = next.RAW.comparisons.mom.modes[mode].retailer_totals.find((r) => r.label === row.label);
    if (!mom) {
      assert.equal(row.fy26, 0);
      assert.deepEqual(row.m26, Array(12).fill(0));
      continue;
    }
    assert.deepEqual(mom.m26, row.m26);
    assert.equal(mom.fy26, row.fy26);
  }
  for (const row of a.retailer_totals) {
    const baseline = b.retailer_totals.find((r) => r.label === row.label);
    if (!baseline) { assert.equal(row.fy26, 0); continue; }
    assert.deepEqual(row.m26, baseline.m25);
    assert.equal(row.fy26, baseline.fy25);
  }
}
// This promo is absent from the December pull; its November volume remains only in MoM's baseline.
const loadedRows = next.RAW.comparisons.mom.modes.blended.promo_rows.filter((r) => r.promo_id === "000JKE4R6" && r.mpg === "Loaded Soups 12/540ml");
assert.equal(loadedRows.length, 1);
assert.equal(loadedRows[0].fy25, 1824);
assert.equal(loadedRows[0].m25[0], 1824);
assert.equal(loadedRows[0].fy26, 0);
assert.ok(!next.RAW.comparisons.yoy.modes.blended.promo_rows.some((r) => r.promo_id === "000JKE4R6"));
const loadedSeparate = next.RAW.comparisons.mom.modes.separate.promo_rows.find((r) => r.promo_id === "000JKE4R6" && r.mpg === "Loaded Soups 288/540ml");
assert.equal(loadedSeparate.fy25, 76);
assert.equal(loadedSeparate.fy26, 0);
assert.equal(loadedSeparate.product_group, "Soups and Hot Bowls Displays");

const conversions = fs.readFileSync("data/display-conversion-audit.csv", "utf8");
for (const fragment of [
  "R&G Small Bag 48/300g,8.0,yes", "SS KComp 48/12ct,8.0,yes", "SS KComp 145/30ct,36.25,yes",
  "Granola Bar 56/5ea,4.666667,yes", "Mixed DRP split: 36 hot chocolate 500g units / regular case pack 12 = 3 cases",
  "Mixed DRP split: 90 hot chocolate units / regular case pack 6 = 15 cases",
  "Mixed DRP split: 60 cappuccino french vanilla units / regular case pack 6 = 10 cases",
]) assert.ok(conversions.includes(fragment), `Approved conversion missing: ${fragment}`);
assert.ok(fs.readFileSync("data/2027/display-conversion-audit.csv", "utf8").includes("288 loaded soup units / regular case pack 12 = 24 cases"));

const source = fs.readFileSync("app/demand-dashboard.jsx", "utf8");
for (const feature of ["Hide 0s", "Quarter", "Blend DRPs into cases", "Inventory Build / Burn - Net Cases", "attachPromoRows", "year-selector", "momAvailable"]) assert.ok(source.includes(feature));
assert.ok(!source.includes('type="file"'));
assert.ok(fs.existsSync("app/2027/page.tsx"));
const css = fs.readFileSync("app/globals.css", "utf8");
for (const selector of [".range-slider", "tr.tot-row td.delta-pos", "tr.tot-row td.delta-neg", "--month-divider-soft", "table.dt .month-end", ".inventory-table-section"]) assert.ok(css.includes(selector));
console.log("2026 and 2027 dashboard data tests passed");
