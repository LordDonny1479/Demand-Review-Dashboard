"""Independently check total forecast source cells, arithmetic and rendered vectors."""

import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from openpyxl import load_workbook

import build_total_forecast_data as source


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--sku-mix", type=Path, required=True)
    args = parser.parse_args()
    errors = []
    counts = Counter()

    def check(condition, message):
        counts["checks"] += 1
        if not condition:
            errors.append(message)

    def close(actual, expected, message):
        check(math.isclose(actual, expected, abs_tol=0.00001), message)

    def rounded(actual, value, message):
        expected = math.floor(value + 0.5) if value >= 0 else math.ceil(value - 0.5)
        check(actual == expected or abs(abs(value) % 1 - 0.5) < 0.000001 and actual in (math.floor(value), math.ceil(value)), message)

    manifest = json.loads(source.MANIFEST.read_text())
    payload = json.loads(source.PUBLIC.read_text())
    approval = json.loads(source.INNOVATION_MAPPINGS.read_text())
    approved_innovation = {r["sku"]: r for r in approval["mappings"]}
    check(payload["META"]["innovation_mappings_sha256"] == source.digest(source.INNOVATION_MAPPINGS), "Approved classification provenance")
    check(source.digest(args.sku_mix) == manifest["demand_review"]["sha256"], "Original SKU Mix hash")
    check(source.digest(source.EXCEEDRA) == manifest["exceedra"]["sha256"], "Original Exceedra hash")
    check(source.digest(source.DEMAND_CSV) == manifest["demand_review"]["snapshot_sha256"], "Captured Canada source hash")
    for filename, sha in manifest["promo_payload_hashes"].items():
        check(source.digest(source.ROOT / "public/data" / filename) == sha, f"Existing promo data unchanged: {filename}")

    workbook = load_workbook(args.sku_mix, read_only=True, data_only=True)
    original_demand = {}
    for n, row in enumerate(workbook["Forecast"].iter_rows(min_row=5, max_col=50, values_only=True), 5):
        if row[7] == "Canada" and row[2]:
            original_demand[n] = row
    workbook.close()
    snapshot = source.read_demand()
    check({int(r["source_row"]) for r in snapshot} == set(original_demand), "Every Canada SKU captured exactly once")
    check(len(snapshot) == len(original_demand), "No duplicated Canada source rows")
    for row in snapshot:
        original = original_demand[int(row["source_row"])]
        check(row["sku"] == str(original[2]).strip(), f"Demand SKU {row['source_row']}")
        for month, field in enumerate(source.MONTH_FIELDS):
            close(float(row[field]), float(original[37 + month] or 0), f"Demand cell row {row['source_row']}, month {month + 1}")
        close(float(row["annual_total"]), float(original[49] or 0), f"Demand AX{row['source_row']}")

    workbook = load_workbook(source.EXCEEDRA, read_only=True, data_only=True)
    raw_exceedra = {}
    parents = []
    for n, row in enumerate(workbook["Report"].iter_rows(min_row=7, values_only=True), 7):
        if not row[1]:
            continue
        values = [float(v or 0) for v in row[2:14]]
        if str(row[1])[:1].isspace():
            raw_exceedra[n] = values
            parents[-1][2].append(n)
        else:
            parents.append([n, values, []])
    workbook.close()
    for row_number, values, children in parents:
        for month, value in enumerate(values):
            close(sum(raw_exceedra[n][month] for n in children), value, f"Exceedra parent row {row_number}, month {month + 1}")

    with (source.FOLDER / "total-forecast-detail.csv").open(encoding="utf-8-sig", newline="") as handle:
        details = list(csv.DictReader(handle))
    represented = defaultdict(set)
    vectors = defaultdict(lambda: {"Exceedra": [0.0] * 12, "Demand Review": [0.0] * 12})
    recipe_keys = Counter()
    mapped_innovation = set()
    for row in details:
        origin, row_number, month = row["source"], int(row["source_row"]), int(row["month_index"])
        expected = raw_exceedra[row_number][month] if origin == "Exceedra" else float(original_demand[row_number][37 + month] or 0)
        factor = float(row["conversion_factor"])
        close(float(row["reported_cases"]), expected, f"Raw case value {origin}/{row_number}/{month}")
        close(float(row["cases"]), expected * factor, f"Case conversion {origin}/{row_number}/{month}")
        if origin == "Demand Review":
            check(factor == 1, f"Demand Review not blended twice {row_number}")
            if row["sku"] in approved_innovation:
                approved = approved_innovation[row["sku"]]
                check((row["product_group"], row["mpg"]) == (approved["product_group"], approved["mpg"]), f"Approved innovation classification {row['sku']}/{month}")
                mapped_innovation.add(row["sku"])
        check(not (row["mpg"].lower() in {"instant matcha 6/320g", "instant matcha 6/320gr"} and (row["product_group"], row["mpg"]) != ("Hot Tea", "Instant Matcha 6/320GR")), f"Matcha has one approved classification {origin}/{row_number}/{month}")
        represented[origin].add(row_number)
        recipe_keys[(origin, row_number, row["mpg"], row["conversion_note"], month)] += 1
        for key in ((None, None), (row["product_group"], None), (row["product_group"], row["mpg"])):
            vectors[key][origin][month] += float(row["cases"])
    check(all(value == 1 for value in recipe_keys.values()), "No duplicated source/component/month detail")
    check(represented["Exceedra"] == set(raw_exceedra), "Every Exceedra SKU included; no parent subtotal counted")
    active_demand = {n for n, r in original_demand.items() if any(float(v or 0) != 0 for v in r[37:49])}
    check(represented["Demand Review"] == active_demand, "Every nonzero Demand Review SKU included")

    group = None
    mpg_groups = defaultdict(set)
    for row in payload["rows"]:
        if row.get("is_total"):
            key = (None, None)
        elif row.get("is_group"):
            group = row["label"]
            key = (group, None)
        else:
            key = (group, row["label"])
            mpg_groups[row["label"]].add(group)
        for origin, monthly, annual in (("Exceedra", "m25", "fy25"), ("Demand Review", "m26", "fy26")):
            for month, value in enumerate(vectors[key][origin]):
                rounded(row[monthly][month], value, f"Table {row['label']}/{origin}/{month}")
            rounded(row[annual], sum(vectors[key][origin]), f"Table {row['label']}/{origin}/annual")
        counts["table_rows"] += 1
    check(all(len(groups) == 1 for groups in mpg_groups.values()), "Each MPG belongs to one product group")
    totals = vectors[(None, None)]
    for origin, field in (("Exceedra", "fy25"), ("Demand Review", "fy26")):
        rounded(payload["stats"][field], sum(totals[origin]), f"Summary {origin}")
    close(sum(totals["Demand Review"]), sum(float(row[49] or 0) for row in original_demand.values()), "Demand full-year total equals original Canada AX sum")
    check(payload["stats"]["delta"] == payload["stats"]["fy26"] - payload["stats"]["fy25"], "Summary delta direction")
    close(sum(vectors[(source.PENDING_GROUP, None)]["Exceedra"]), 4000, "Approved pending display cases retained")
    active_innovation = [r for r in snapshot if r["sku"].startswith("Budget TLS SKU #") and any(float(r[f]) for f in source.MONTH_FIELDS)]
    check(len(active_innovation) == 15, "Fifteen innovation SKUs retained")
    check(mapped_innovation == set(approved_innovation), "Every approved innovation SKU included")
    check(payload["META"]["mapped_innovation_count"] == 15, "All fifteen innovation SKUs mapped")
    close(payload["META"]["mapped_innovation_cases"], sum(float(r["annual_total"]) for r in active_innovation), "Every innovation case retained")
    check(payload["META"]["unassigned_innovation_count"] == 0 and payload["META"]["unassigned_innovation_cases"] == 0, "No approved innovation left unassigned")
    check(not any(r["label"] == source.INNOVATION_GROUP for r in payload["rows"]), "Empty unassigned group removed")
    check(sum(float(r["cases"]) < 0 for r in details if r["source"] == "Demand Review") == 15, "All fifteen negative source adjustments retained")

    expected_recipes = {
        "6320924585": {"HB Hot Chocolate 12/500g": 10, "HB Hot Chocolate 12/450g": 10},
        "6320920672": {"HB Hot Chocolate 12/500g": 1.5, "HB Hot Chocolate 12/450g": 1.5},
        "6320915034": {"HB Hot Chocolate 12/500g": 1.5, "HB Hot Chocolate 5/8ct": 1.8, "HB Cappuccino 5/8ct": 1.8},
        "6320924394": {"HB Hot Chocolate 6/1.5kg": 15, "HB Cappuccino 6/1kg": 10},
        "TDSHLS-288/540": {"Loaded Soups 12/540ml": 24},
    }
    for sku, recipe in expected_recipes.items():
        actual = {r["mpg"]: float(r["conversion_factor"]) for r in details if r["source"] == "Exceedra" and sku in r["sku"].split(" / ")}
        check(actual == recipe, f"Approved mixed-display formula {sku}")
    report = {"result": "FAIL" if errors else "PASS", "checks": dict(counts), "sources": {"Exceedra": manifest["exceedra"]["sha256"], "Demand Review": manifest["demand_review"]["sha256"]}, "exceedra_parent_rows": len(parents), "exceedra_sku_rows": len(raw_exceedra), "demand_canada_rows": len(original_demand), "detail_rows": len(details), "exact_totals": {key: sum(value) for key, value in totals.items()}, "displayed_stats": payload["stats"], "pending_display_cases": 4000, "unassigned_innovation_cases": payload["META"]["unassigned_innovation_cases"], "negative_cells_retained": 15, "existing_promo_datasets_unchanged": True, "errors": errors}
    report["innovation_mapping_approval"] = {"date": approval["approved_date"], "sha256": source.digest(source.INNOVATION_MAPPINGS), "mapped_skus": len(mapped_innovation), "cases": payload["META"]["mapped_innovation_cases"]}
    (source.FOLDER / "reconciliation-audit.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))
    if errors:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
