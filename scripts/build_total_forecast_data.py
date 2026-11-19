"""Build the all-Canada 2027 total forecast comparison without refreshing promos."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

from openpyxl import load_workbook

import build_dashboard_data as mapping


ROOT = Path(__file__).resolve().parents[1]
FOLDER = ROOT / "data" / "total-forecast"
RAW = FOLDER / "raw"
EXCEEDRA = RAW / "Exceedra Total Forecast 2027 - 2026-11-15.xlsx"
DEMAND_CSV = RAW / "Demand Review SKU Mix 2027 - 2026-11-15.csv"
MANIFEST = FOLDER / "source-manifest-2026-11-15.json"
INNOVATION_MAPPINGS = FOLDER / "innovation-mappings.json"
PUBLIC = ROOT / "public" / "data" / "total-forecast-2027.json"
MONTH_FIELDS = [f"2027-{month:02d}" for month in range(1, 13)]
INNOVATION_GROUP = "Innovation - MPG unassigned"
PENDING_GROUP = "Display MPG allocation pending"
PENDING_DISPLAY = "TDL GBR/ORG12CT/FVC10CT SS 1/2 DRP 240CT"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def approved_classifications():
    approval = json.loads(INNOVATION_MAPPINGS.read_text(encoding="utf-8"))
    records = approval["mappings"]
    by_sku = {row["sku"]: row for row in records}
    if len(by_sku) != len(records) or any(not row.get("product_group") or not row.get("mpg") for row in records):
        raise ValueError("Approved innovation mappings contain duplicate SKUs or empty targets")
    return approval, by_sku


def classify_mpg(group, mpg, approval):
    for row in approval["mpg_reclassifications"]:
        if (group, mpg) == (row["from_product_group"], row["from_mpg"]):
            return row["product_group"], row["mpg"]
    return group, mpg


def normalized(value):
    text = re.sub(r"(\d)\s*GR\b", r"\1G", mapping.clean(value).upper())
    return re.sub(r"[^A-Z0-9]", "", text)


def numeric(value, location, blank_zero=False):
    if value in (None, "") and blank_zero:
        return 0.0
    if isinstance(value, bool):
        raise ValueError(f"{location}: boolean is not a case forecast")
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{location}: missing or invalid case forecast {value!r}") from error
    if not math.isfinite(result):
        raise ValueError(f"{location}: non-finite forecast")
    return result


def capture_demand(source):
    workbook = load_workbook(source, read_only=True, data_only=True)
    sheet = workbook["Forecast"]
    headers = next(sheet.iter_rows(min_row=4, max_row=4, max_col=50, values_only=True))
    for month, header in enumerate(headers[37:49], 1):
        if not isinstance(header, datetime) or (header.year, header.month) != (2027, month):
            raise ValueError("Forecast AL:AW must be Jan-Dec 2027")
    records = []
    for source_row, row in enumerate(sheet.iter_rows(min_row=5, max_col=50, values_only=True), 5):
        if mapping.clean(row[7]) != "Canada" or not row[2]:
            continue
        values = [numeric(value, f"Forecast row {source_row} month {month + 1}", blank_zero=True) for month, value in enumerate(row[37:49])]
        annual = numeric(row[49], f"Forecast AX{source_row}", blank_zero=True)
        if not math.isclose(sum(values), annual, abs_tol=0.00001):
            raise ValueError(f"Forecast AX{source_row} differs from its twelve months")
        records.append({
            "source_row": source_row,
            "sku": mapping.clean(row[2]),
            "description": mapping.clean(row[5]),
            "category": mapping.clean(row[6]),
            "country": "Canada",
            "copack": mapping.clean(row[4]),
            "active": mapping.clean(row[9]),
            **dict(zip(MONTH_FIELDS, values)),
            "annual_total": annual,
        })
    workbook.close()
    RAW.mkdir(parents=True, exist_ok=True)
    mapping.write_csv(DEMAND_CSV, list(records[0]), records)
    manifest = {
        "comparison_year": 2027,
        "created_date": "2026-11-15",
        "exceedra": {"original_name": "ExcelExport0.xlsx", "file": EXCEEDRA.name, "sha256": digest(EXCEEDRA), "sheet": "Report", "metric": "Sales Fcst DU", "forecast_columns": "C:N", "scope": "Canada"},
        "demand_review": {"original_name": source.name, "sha256": digest(source), "sheet": "Forecast", "forecast_columns": "AL:AW", "annual_check_column": "AX", "country_column": "H", "country": "Canada", "snapshot_file": DEMAND_CSV.name, "snapshot_sha256": digest(DEMAND_CSV), "rows": len(records)},
        "decisions": [
            "All Canada, including Amazon and Costco; existing promo datasets are unchanged.",
            "Demand Review is already blended. Do not convert or add display components again.",
            "Retain all supplied negative adjustments.",
            "Keep Budget TLS innovation SKUs unassigned and include their cases in totals.",
            "Keep 100 GBR/ORG12CT/FVC10CT displays at 40 cases each in the pending MPG allocation section; include all 4000 cases in totals.",
        ],
        "promo_payload_hashes": {file: digest(ROOT / "public" / "data" / file) for file in ("promo-dashboard-data.json", "promo-dashboard-data-2027.json")},
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2), encoding="utf-8")


def read_demand():
    with DEMAND_CSV.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def read_exceedra():
    workbook = load_workbook(EXCEEDRA, read_only=True, data_only=True)
    sheet = workbook["Report"]
    headers = next(sheet.iter_rows(min_row=5, max_row=5, values_only=True))
    metrics = next(sheet.iter_rows(min_row=6, max_row=6, values_only=True))
    for index, month in enumerate(mapping.MONTHS, 2):
        if not str(headers[index]).startswith(month) or "'27" not in str(headers[index]) or metrics[index] != "Sales Fcst DU":
            raise ValueError(f"Report forecast column {index + 1} is not {month} 2027 Sales Fcst DU")
    groups = []
    country = None
    for source_row, row in enumerate(sheet.iter_rows(min_row=7, values_only=True), 7):
        if not row[1]:
            continue
        if row[0]:
            country = mapping.clean(row[0])
        if country != "Canada":
            raise ValueError(f"Unexpected Exceedra scope at row {source_row}: {country}")
        label = str(row[1])
        values = [numeric(v, f"Report row {source_row} month {i + 1}", blank_zero=True) for i, v in enumerate(row[2:14])]
        record = {"source_row": source_row, "description": label.strip(), "values": values}
        if label[:1].isspace():
            if not groups:
                raise ValueError("Exceedra SKU appears before an MPG parent")
            groups[-1]["children"].append(record)
        else:
            groups.append({**record, "children": []})
    workbook.close()
    for group in groups:
        if not group["children"]:
            raise ValueError(f"MPG has no SKU detail: {group['description']}")
        for month in range(12):
            if not math.isclose(sum(child["values"][month] for child in group["children"]), group["values"][month], abs_tol=0.000001):
                raise ValueError(f"Exceedra SKU lines do not reconcile: {group['description']} / {month + 1}")
    return groups


def conversion_signature(conversion, record):
    return tuple(sorted((mapping.pretty_pack_size(c["base_pack_size"]), c.get("product_group") or mapping.product_group_label(mapping.pretty_pack_size(c["base_pack_size"]), record["planner"], record["segment"]), round(c["conversion"], 10)) for c in conversion["components"]))


def build():
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    approval, innovation_by_sku = approved_classifications()
    if digest(EXCEEDRA) != manifest["exceedra"]["sha256"] or digest(DEMAND_CSV) != manifest["demand_review"]["snapshot_sha256"]:
        raise ValueError("A captured source changed without updating its provenance")
    for file, sha in manifest["promo_payload_hashes"].items():
        if digest(ROOT / "public" / "data" / file) != sha:
            raise ValueError(f"Existing promo data changed: {file}")
    demand = read_demand()
    groups = read_exceedra()
    products, items, pack_groups = mapping.load_products()
    conversion_rows = [row for cfg in mapping.COMPARISON_CONFIGS.values() for row in mapping.raw_demand_rows(items, pack_groups, cfg["sheets"])]
    lookup = mapping.build_base_pack_lookup(products, conversion_rows)
    names = defaultdict(dict)
    pack_records = defaultdict(list)
    for record in products:
        pack_records[normalized(record["pack_size"])].append(record)
        if record["item_id"]:
            names[normalized(record["item"])][record["item_id"]] = record
    for row in demand:
        if row["sku"] in items:
            names[normalized(row["description"])][row["sku"]] = items[row["sku"]]
    details = []
    conversions = []
    innovation = []
    mapped_innovation = []

    def add(source, source_row, sku, description, source_mpg, group, mpg, values, factor, note):
        group, mpg = classify_mpg(group, mpg, approval)
        for month, value in enumerate(values):
            details.append({"source": source, "source_row": source_row, "sku": sku, "description": description, "source_mpg": source_mpg, "product_group": group, "mpg": mpg, "month": mapping.MONTHS[month], "month_index": month, "reported_cases": value, "conversion_factor": factor, "cases": value * factor, "conversion_note": note})

    for group in groups:
        source_mpg = group["description"]
        for child in group["children"]:
            description = child["description"]
            if normalized(description) == normalized(PENDING_DISPLAY):
                add("Exceedra", child["source_row"], "", description, source_mpg, PENDING_GROUP, description, child["values"], 40.0, "Approved pending allocation: 240 selling units / 6 per regular case = 40 cases; 12ct/10ct MPG split not supplied")
                conversions.append({"source_row": child["source_row"], "description": description, "source_mpg": source_mpg, "target_mpg": description, "product_group": PENDING_GROUP, "cases_per_reported_unit": 40.0, "status": "MPG allocation pending"})
                continue
            candidates = list(names.get(normalized(description), {}).values())
            if normalized(source_mpg) == normalized("LOADED SOUPS 288/540ML"):
                record = mapping.fallback_product_record("TDSHLS-288/540", source_mpg)
                candidates = [{**record, "item_id": "TDSHLS-288/540", "item": description}]
            if not candidates:
                if mapping.is_display_text(description, source_mpg):
                    raise ValueError(f"Unmapped Exceedra display: {description}")
                regular_pack = [r for r in pack_records[normalized(source_mpg)] if not r["is_display"]]
                if regular_pack:
                    known_groups = {mapping.product_group_label(mapping.pretty_pack_size(r["pack_size"]), r["planner"], r["segment"]) for r in regular_pack}
                    if len(known_groups) != 1:
                        raise ValueError(f"Conflicting master groups for MPG: {source_mpg}")
                    record = regular_pack[0]
                else:
                    record = mapping.fallback_product_record("EXCEEDRA", source_mpg)
                if not record:
                    raise ValueError(f"Unmapped Exceedra MPG: {source_mpg}")
                candidates = [{**record, "item_id": "", "item": description}]
            recipes = []
            for record in candidates:
                row = {"product_id": record["item_id"], "product": description, "product_record": record, "is_display_product": record["is_display"] or mapping.is_display_text(description)}
                conversion = mapping.conversion_for_row(row, lookup)
                if any("without matching regular pack" in c["conversion_note"] for c in conversion["components"]):
                    raise ValueError(f"Exceedra display conversion unavailable: {description}")
                recipes.append((record, conversion))
            if len({conversion_signature(conversion, record) for record, conversion in recipes}) != 1:
                raise ValueError(f"Ambiguous SKU description: {description}")
            record, conversion = recipes[0]
            for component in conversion["components"]:
                mpg = mapping.pretty_pack_size(component["base_pack_size"])
                target_group = component.get("product_group") or mapping.product_group_label(mpg, record["planner"], record["segment"])
                add("Exceedra", child["source_row"], " / ".join(sorted({r["item_id"] for r, _ in recipes})), description, source_mpg, target_group, mpg, child["values"], component["conversion"], component["conversion_note"])
                if conversion["unit_type"] == "DRP":
                    conversions.append({"source_row": child["source_row"], "description": description, "source_mpg": source_mpg, "target_mpg": mpg, "product_group": target_group, "cases_per_reported_unit": component["conversion"], "status": "Approved conversion"})

    for row in demand:
        values = [numeric(row[field], f"Demand Review row {row['source_row']} / {field}") for field in MONTH_FIELDS]
        if not any(values):
            continue
        record = items.get(row["sku"])
        note = "Already blended regular cases; retained as supplied"
        if row["sku"].startswith("Budget TLS SKU #"):
            approved = innovation_by_sku.get(row["sku"])
            if approved:
                target_group, mpg = approved["product_group"], approved["mpg"]
                mapped_innovation.append({"sku": row["sku"], "description": row["description"], "source_row": int(row["source_row"]), "product_group": target_group, "mpg": mpg, "cases": sum(values)})
                note += f"; classification approved {approval['approved_date']}"
                if approved.get("note"):
                    note += f"; {approved['note']}"
            else:
                target_group = INNOVATION_GROUP
                mpg = row["description"]
                innovation.append({"sku": row["sku"], "description": mpg, "cases": sum(values)})
        else:
            if not record:
                raise ValueError(f"Unmapped Demand Review SKU: {row['sku']}")
            if record["is_display"] or row["copack"] == "C":
                raise ValueError(f"Demand Review contains a nonzero display despite its blended-source definition: {row['sku']}")
            mpg = mapping.pretty_pack_size(record["pack_size"])
            target_group = mapping.product_group_label(mpg, record["planner"], record["segment"])
        add("Demand Review", int(row["source_row"]), row["sku"], row["description"], "", target_group, mpg, values, 1.0, note)

    mode_rows = [{"banner": "Canada", "period_key": "base" if r["source"] == "Exceedra" else "comparison", "month_index": r["month_index"], "product_group": r["product_group"], "mpg": r["mpg"], "cases": r["cases"]} for r in details]
    table = mapping.build_product_table(mode_rows)
    assigned_mpgs = [r["label"] for r in table if r.get("is_mpg") and r.get("parent_key") not in {mapping.hierarchy_key("group", INNOVATION_GROUP), mapping.hierarchy_key("group", PENDING_GROUP)}]
    if len(assigned_mpgs) != len(set(assigned_mpgs)):
        raise ValueError("An MPG was split across multiple product groups")
    total = table[-1]
    base, current = total["fy25"], total["fy26"]
    pending_cases = sum(r["cases"] for r in details if r["product_group"] == PENDING_GROUP)
    pending_units = sum(r["reported_cases"] for r in details if r["product_group"] == PENDING_GROUP)
    payload = {
        "MONTHS": mapping.MONTHS,
        "rows": table,
        "stats": {"fy25": base, "fy26": current, "delta": current - base, "delta_pct": round((current - base) / abs(base) * 100, 1) if base else None, "banners": sum(r.get("is_mpg", False) and r.get("parent_key") not in {mapping.hierarchy_key("group", INNOVATION_GROUP), mapping.hierarchy_key("group", PENDING_GROUP)} for r in table)},
        "META": {"dashboard_year": 2027, "created_date": "2026-11-15", "scope": "All Canada including Amazon and Costco", "exceedra_as_of": "Nov 15, 2026", "demand_review_as_of": "2027 SKU Mix", "exceedra_source": "ExcelExport0.xlsx - Report", "demand_review_source": "TDL SKU Mix_Case Comp_2027.xlsx", "unassigned_innovation_count": len(innovation), "unassigned_innovation_cases": sum(r["cases"] for r in innovation), "pending_display_cases": pending_cases, "pending_display_count": pending_units, "exceedra_mpg_rows": len(groups), "exceedra_sku_rows": sum(len(g["children"]) for g in groups), "demand_review_canada_rows": len(demand), "negative_forecast_cells_retained": sum(r["cases"] < 0 for r in details if r["source"] == "Demand Review"), "methodology": "Monthly Sales Fcst DU at SKU level, excluding parent subtotals; Exceedra displays converted with approved recipes. Canada Forecast AL:AW retained as supplied. Delta = Demand Review - Exceedra. No positive-only promo filter or execution-date proration applies to monthly total forecasts."},
    }
    payload["META"].update({"mapped_innovation_count": len(mapped_innovation), "mapped_innovation_cases": sum(r["cases"] for r in mapped_innovation), "innovation_mappings_approved_date": approval["approved_date"], "innovation_mappings_sha256": digest(INNOVATION_MAPPINGS)})
    FOLDER.mkdir(parents=True, exist_ok=True)
    mapping.write_csv(FOLDER / "total-forecast-detail.csv", list(details[0]), details)
    mapping.write_csv(FOLDER / "display-conversion-audit.csv", list(conversions[0]), conversions)
    controls = [{"source_row": g["source_row"], "mpg": g["description"], **dict(zip(MONTH_FIELDS, g["values"]))} for g in groups]
    mapping.write_csv(FOLDER / "exceedra-parent-controls.csv", list(controls[0]), controls)
    (FOLDER / "innovation-unassigned.json").write_text(json.dumps(innovation, indent=2), encoding="utf-8")
    (FOLDER / "innovation-mapping-audit.json").write_text(json.dumps({"approved_date": approval["approved_date"], "mappings_sha256": digest(INNOVATION_MAPPINGS), "rows": mapped_innovation}, indent=2), encoding="utf-8")
    PUBLIC.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return payload


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--capture-demand", type=Path)
    args = parser.parse_args()
    if args.capture_demand:
        capture_demand(args.capture_demand)
    result = build()
    print(json.dumps({"stats": result["stats"], "metadata": result["META"]}, indent=2))
