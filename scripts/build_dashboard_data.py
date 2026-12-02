from __future__ import annotations

import calendar
import csv
import json
import math
import re
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
YOY_2025_XLSX = RAW_DIR / "DR 2025 - 2026-12-02 (EXCEXP_TLS_000JN1VVL).xlsx"
NOVEMBER_2026_XLSX = RAW_DIR / "DR 2026 - 2026-11-13 (EXCEXP_TLS_000JM9O15).xlsx"
NOVEMBER_2027_XLSX = RAW_DIR / "DR 2027 - 2026-11-13 (ExcelExport0).xlsx"
DECEMBER_2026_XLSX = RAW_DIR / "DR 2026 - 2026-12-02 (EXCEXP_TLS_000JN1VVB).xlsx"
DECEMBER_2027_XLSX = RAW_DIR / "DR 2027 - 2026-12-02 (2027 promoexport 12-2).xlsx"
REFRESH_DATE = "2026-12-02"
PROMO_FUNDS = ("TDL PROMOTIONAL FUND",)
PRODUCT_XLSX = RAW_DIR / "Product List 20260629 (2).xlsx"
MARKET_XLSX = RAW_DIR / "Market List.xlsx"

OUTPUT_MODULE = ROOT / "app" / "data" / "promo-yoy-data.js"
PUBLIC_DASHBOARD_JSON = ROOT / "public" / "data" / "promo-dashboard-data.json"
OUTPUT_DASHBOARD_JSON = ROOT / "data" / "promo-yoy-dashboard.json"
OUTPUT_MOM_DASHBOARD_JSON = ROOT / "data" / "promo-mom-dashboard.json"
OUTPUT_DETAIL = ROOT / "data" / "promo-yoy-detail.csv"
OUTPUT_MOM_DETAIL = ROOT / "data" / "promo-mom-detail.csv"
OUTPUT_INVENTORY_DETAIL = ROOT / "data" / "promo-yoy-inventory-detail.csv"
OUTPUT_MOM_INVENTORY_DETAIL = ROOT / "data" / "promo-mom-inventory-detail.csv"
OUTPUT_EXCLUDED = ROOT / "data" / "promo-yoy-excluded-rows.csv"
OUTPUT_MOM_EXCLUDED = ROOT / "data" / "promo-mom-excluded-rows.csv"
OUTPUT_DISPLAY_AUDIT = ROOT / "data" / "display-conversion-audit.csv"
OUTPUT_SUMMARY = ROOT / "data" / "dashboard-summary.json"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
PERIOD_KEYS = ("base", "comparison")
STATUS_BY_YEAR = {
    2025: {"Closed", "Committed"},
    2026: {"Closed", "Planned", "Committed"},
    2027: {"Closed", "Planned", "Committed"},
}

COMPARISON_CONFIGS = {
    "yoy": {
        "label": "YoY",
        "sheets": [
            {"workbook": YOY_2025_XLSX, "name": "Rebates", "period_key": "base", "label": "2025", "short_label": "'25", "actual_year": 2025, "report_date": REFRESH_DATE, "allowed_funds": PROMO_FUNDS},
            {"workbook": DECEMBER_2026_XLSX, "name": "Rebates", "period_key": "comparison", "label": "2026", "short_label": "'26", "actual_year": 2026, "report_date": REFRESH_DATE, "allowed_funds": PROMO_FUNDS},
        ],
        "period_labels": {
            "base": "2025",
            "comparison": "2026",
            "base_short": "'25",
            "comparison_short": "'26",
            "base_stat": "FY 2025 Cases",
            "comparison_stat": "FY 2026 Cases",
            "delta": "Delta",
            "delta_stat": "YoY Delta Cases",
            "pct_stat": "YoY %",
            "legend": "Grey = 2025 | Bold = 2026 | Full Year delta includes %",
        },
    },
    "mom": {
        "label": "MoM",
        "sheets": [
            {"workbook": NOVEMBER_2026_XLSX, "name": "Rebates", "period_key": "base", "label": "November", "short_label": "November", "actual_year": 2026},
            {"workbook": DECEMBER_2026_XLSX, "name": "Rebates", "period_key": "comparison", "label": "December", "short_label": "December", "actual_year": 2026, "report_date": REFRESH_DATE, "allowed_funds": PROMO_FUNDS},
        ],
        "period_labels": {
            "base": "November",
            "comparison": "December",
            "base_short": "November",
            "comparison_short": "December",
            "base_stat": "November Cases",
            "comparison_stat": "December Cases",
            "delta": "Change",
            "delta_stat": "MoM Change Cases",
            "pct_stat": "MoM %",
            "legend": "Grey = November pull | Bold = December pull | Full Year change includes %",
        },
    },
}

COMPARISON_CONFIGS_BY_YEAR = {
    2026: COMPARISON_CONFIGS,
    2027: {
        "yoy": {
            "label": "YoY",
            "sheets": [
                {"workbook": DECEMBER_2026_XLSX, "name": "Rebates", "period_key": "base", "label": "2026", "short_label": "'26", "actual_year": 2026, "report_date": REFRESH_DATE, "allowed_funds": PROMO_FUNDS},
                {"workbook": DECEMBER_2027_XLSX, "name": "Rebates", "period_key": "comparison", "label": "2027", "short_label": "'27", "actual_year": 2027, "report_date": REFRESH_DATE, "allowed_funds": PROMO_FUNDS},
            ],
            "period_labels": {
                "base": "2026", "comparison": "2027", "base_short": "'26", "comparison_short": "'27",
                "base_stat": "FY 2026 Cases", "comparison_stat": "FY 2027 Cases",
                "delta": "Delta", "delta_stat": "YoY Delta Cases", "pct_stat": "YoY %",
                "legend": "Grey = 2026 | Bold = 2027 | Full Year delta includes %",
            },
        },
        "mom": {
            "label": "MoM",
            "sheets": [
                {"workbook": NOVEMBER_2027_XLSX, "name": "Rebates", "period_key": "base", "label": "November", "short_label": "November", "actual_year": 2027},
                {"workbook": DECEMBER_2027_XLSX, "name": "Rebates", "period_key": "comparison", "label": "December", "short_label": "December", "actual_year": 2027, "report_date": REFRESH_DATE, "allowed_funds": PROMO_FUNDS},
            ],
            "period_labels": {
                "base": "November", "comparison": "December", "base_short": "November", "comparison_short": "December",
                "base_stat": "November Cases", "comparison_stat": "December Cases",
                "delta": "Change", "delta_stat": "MoM Change Cases", "pct_stat": "MoM %",
                "legend": "Grey = November pull | Bold = December pull | Full Year change includes %",
            },
        },
    },
}


def output_paths(dashboard_year=2026):
    folder = ROOT / "data" if dashboard_year == 2026 else ROOT / "data" / str(dashboard_year)
    filename = "promo-dashboard-data.json" if dashboard_year == 2026 else f"promo-dashboard-data-{dashboard_year}.json"
    return {
        "folder": folder,
        "public": ROOT / "public" / "data" / filename,
        "dashboard": folder / "promo-yoy-dashboard.json",
        "mom_dashboard": folder / "promo-mom-dashboard.json",
        "summary": folder / "dashboard-summary.json",
        "displays": folder / "display-conversion-audit.csv",
    }

BANNER_ORDER = []

GROUP_ORDER = [
    "Granola",
    "Hot Chocolate",
    "Sweet & Creamy",
    "Cold Beverage",
    "Syrups",
    "Instant",
    "Nespresso",
    "Roast & Ground",
    "Single Serve",
    "Soups and Hot Bowls",
    "Condensed Soup",
    "Tassimo",
    "Hot Tea",
    "Sauces",
    "Dairy",
    "Biscuit Mixes",
    "Timbits",
    "Other",
]

DATA_MODES = {
    "blended": "Blend DRPs/displays into regular-case equivalents",
    "separate": "Keep DRPs/displays separate and count each display as 1 case",
}

ROLLUP_EXCLUDED_BANNERS = {"Amazon", "Costco"}
SITE_EXCLUDED_BANNERS = {"Canada"}
EXCLUDED_PROMO_IDS = {"000JLNZBT"}

FOCUS_RETAILER_BANNERS = {
    "Canadian Tire",
    "Fed Coop",
    "Giant Tiger",
    "Loblaw",
    "Metro Ontario",
    "Metro Quebec",
    "PFG",
    "SDM",
    "Sobeys Quebec",
    "Sobeys ROC",
    "Walmart",
}
SPECIAL_RETAILER_TAB_BANNERS = {"Amazon", "Costco"}
NON_MULO_BANNERS = SPECIAL_RETAILER_TAB_BANNERS
CHANGE_VISIBILITY_THRESHOLD = 0.05
MARKET_OVERRIDES = {"CG-LCL": "Loblaw"}

DISPLAY_RE = re.compile(
    r"DISPLAY|DISPLAYER|\bDISP\b|\bDRP\b|1/2\s*DRP|HALF\s*DRP|PDQ|DISPLY",
    re.IGNORECASE,
)
PACK_RE = re.compile(
    r"(\d+(?:\.\d+)?)\s*/\s*"
    r"(\d+(?:\.\d+)?(?:\s*/\s*\d+(?:\.\d+)?)?\s*(?:GR|G|KG|ML|L|CT|EA|LB))",
    re.IGNORECASE,
)
CATEGORY_FALLBACKS = {
    "TDSSKC": {
        "pack_size": "SS KComp Unspecified",
        "planner": "Single Serve",
        "segment": "Single Serve",
    },
    "TDRG": {
        "pack_size": "R&G Unspecified",
        "planner": "Roast & Ground",
        "segment": "Roast & Ground",
    },
}
HB_MIX_BASE_PACK_SIZE = "HB MIX 4/24EA"
HB_MIX_BASE_PACK_QTY = 4.0
MIXED_DRP_COMPONENTS = {
    "TDSHLS-288/540": [
        {
            "base_pack_size": "LOADED SOUPS 12/540ML",
            "product_group": "Soups and Hot Bowls",
            "component_label": "loaded soup",
            "units": 288.0,
            "case_pack_qty": 12.0,
        },
    ],
    "6320915034": [
        {
            "base_pack_size": "HB HOT CHOCOLATE 12/500GR",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate 500g",
            "units": 18.0,
            "case_pack_qty": 12.0,
        },
        {
            "base_pack_size": "HB HOT CHOCOLATE 5/8CT",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate packet",
            "units": 9.0,
            "case_pack_qty": 5.0,
        },
        {
            "base_pack_size": "HB CAPPUCCINO 5/8CT",
            "product_group": "Sweet & Creamy",
            "component_label": "cappuccino french vanilla packet",
            "units": 9.0,
            "case_pack_qty": 5.0,
        },
    ],
    "6320920672": [
        {
            "base_pack_size": "HB HOT CHOCOLATE 12/500GR",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate 500g",
            "units": 18.0,
            "case_pack_qty": 12.0,
        },
        {
            "base_pack_size": "HB HOT CHOCOLATE 12/450GR",
            "product_group": "Hot Chocolate",
            "component_label": "candy cane hot chocolate",
            "units": 18.0,
            "case_pack_qty": 12.0,
        },
    ],
    "6320920674": [
        {
            "base_pack_size": "SS KCOMP 6/10CT",
            "product_group": "Single Serve",
            "component_label": "winter blend k-cup",
            "units": 24.0,
            "case_pack_qty": 6.0,
        },
        {
            "base_pack_size": "SS KCOMP 6/10CT",
            "product_group": "Single Serve",
            "component_label": "cappuccino french vanilla k-cup",
            "units": 12.0,
            "case_pack_qty": 6.0,
        },
        {
            "base_pack_size": "HB HOT CHOCOLATE 6/10CT",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate k-cup",
            "units": 12.0,
            "case_pack_qty": 6.0,
        },
    ],
    "6320920675": [
        {
            "base_pack_size": "R&G SMALL BAG 6/300GR",
            "product_group": "Roast & Ground",
            "component_label": "original roast and ground",
            "units": 24.0,
            "case_pack_qty": 6.0,
        },
        {
            "base_pack_size": "R&G SMALL BAG 6/283GR",
            "product_group": "Roast & Ground",
            "component_label": "special edition roast and ground",
            "units": 24.0,
            "case_pack_qty": 6.0,
        },
    ],
    "6320920678": [
        {
            "base_pack_size": "SS KCOMP 6/10CT",
            "product_group": "Single Serve",
            "component_label": "winter blend k-cup",
            "units": 12.0,
            "case_pack_qty": 6.0,
        },
        {
            "base_pack_size": "SS KCOMP 6/10CT",
            "product_group": "Single Serve",
            "component_label": "cappuccino french vanilla k-cup",
            "units": 6.0,
            "case_pack_qty": 6.0,
        },
        {
            "base_pack_size": "HB HOT CHOCOLATE 6/10CT",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate k-cup",
            "units": 6.0,
            "case_pack_qty": 6.0,
        },
    ],
    "6320920753": [
        {
            "base_pack_size": "SS KCOMP 6/10CT",
            "product_group": "Single Serve",
            "component_label": "winter blend k-cup",
            "units": 24.0,
            "case_pack_qty": 6.0,
        },
        {
            "base_pack_size": "SS KCOMP 6/10CT",
            "product_group": "Single Serve",
            "component_label": "cappuccino french vanilla k-cup",
            "units": 12.0,
            "case_pack_qty": 6.0,
        },
        {
            "base_pack_size": "SS KCOMP 6/12CT",
            "product_group": "Single Serve",
            "component_label": "original k-cup",
            "units": 12.0,
            "case_pack_qty": 6.0,
        },
    ],
    "6320924585": [
        {
            "base_pack_size": "HB HOT CHOCOLATE 12/500GR",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate 500g",
            "units": 120.0,
            "case_pack_qty": 12.0,
        },
        {
            "base_pack_size": "HB HOT CHOCOLATE 12/450GR",
            "product_group": "Hot Chocolate",
            "component_label": "candy cane hot chocolate",
            "units": 120.0,
            "case_pack_qty": 12.0,
        },
    ],
    "6320925922": [
        {
            "base_pack_size": "INSTANT COFFEE 12/100GR",
            "product_group": "Instant",
            "component_label": "instant coffee",
            "units": 192.0,
            "case_pack_qty": 12.0,
        },
        {
            "base_pack_size": "SYRUPS 12/470ML",
            "product_group": "Syrups",
            "component_label": "iced coffee syrup",
            "units": 96.0,
            "case_pack_qty": 12.0,
        },
    ],
    "6320924394": [
        {
            "base_pack_size": "HB HOT CHOCOLATE 6/1.5KG",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate",
            "units": 90.0,
            "case_pack_qty": 6.0,
        },
        {
            "base_pack_size": "HB CAPPUCCINO 6/1KG",
            "product_group": "Sweet & Creamy",
            "component_label": "cappuccino french vanilla",
            "units": 60.0,
            "case_pack_qty": 6.0,
        },
    ],
    "TDHBMX-36/1": [
        {
            "base_pack_size": "HB HOT CHOCOLATE 12/500GR",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate 500g",
            "units": 18.0,
            "case_pack_qty": 12.0,
        },
        {
            "base_pack_size": "HB HOT CHOCOLATE 5/8CT",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate packet",
            "units": 9.0,
            "case_pack_qty": 5.0,
        },
        {
            "base_pack_size": "HB CAPPUCCINO 5/8CT",
            "product_group": "Sweet & Creamy",
            "component_label": "cappuccino french vanilla packet",
            "units": 9.0,
            "case_pack_qty": 5.0,
        },
    ],
    "TDHBHC-36/1": [
        {
            "base_pack_size": "HB HOT CHOCOLATE 12/500GR",
            "product_group": "Hot Chocolate",
            "component_label": "hot chocolate 500g",
            "units": 36.0,
            "case_pack_qty": 12.0,
        },
    ],
}


def clean(value) -> str:
    return "" if value is None else str(value).strip()


def number(value) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def as_date(value) -> date | None:
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return None


def is_display_text(*parts: str) -> bool:
    return bool(DISPLAY_RE.search(" ".join(part for part in parts if part)))


def normalize_unit(unit: str) -> str:
    return clean(unit).upper().replace(" ", "").replace("GR", "G")


def parse_pack(text: str):
    match = PACK_RE.search(clean(text).upper())
    if not match:
        return None
    return float(match.group(1)), normalize_unit(match.group(2))


def format_qty(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:g}"


def pretty_unit(unit: str) -> str:
    unit = normalize_unit(unit)
    for suffix in ("KG", "ML", "CT", "EA", "LB", "L", "G"):
        if unit.endswith(suffix):
            return f"{unit[:-len(suffix)]}{suffix.lower()}"
    return unit.lower()


def pretty_label(text: str) -> str:
    replacements = {
        "R&G": "R&G",
        "SS": "SS",
        "KCOMP": "KComp",
        "NCOMP": "NComp",
        "HB": "HB",
        "CB": "CB",
        "RTD": "RTD",
        "FVC": "FVC",
        "TDL": "TDL",
        "KCUP": "K-Cup",
    }
    parts = []
    for token in re.split(r"(\s+)", clean(text)):
        if token.isspace():
            parts.append(token)
            continue
        parts.append(replacements.get(token.upper(), token.capitalize()))
    return "".join(parts).strip()


def pretty_pack_size(pack_size: str) -> str:
    text = clean(pack_size)
    match = PACK_RE.search(text.upper())
    if not match:
        return pretty_label(text)
    prefix = text[: match.start()].strip()
    qty = format_qty(float(match.group(1)))
    unit = pretty_unit(match.group(2))
    return f"{pretty_label(prefix)} {qty}/{unit}".strip()


def load_market_map():
    if not MARKET_XLSX.exists():
        raise FileNotFoundError(f"Missing market mapping workbook: {MARKET_XLSX}")

    workbook = load_workbook(MARKET_XLSX, read_only=True, data_only=True)
    sheet = workbook.active
    market_map = {}
    banner_order = []

    for row in sheet.iter_rows(values_only=True):
        market = clean(row[0] if len(row) > 0 else "")
        banner = clean(row[1] if len(row) > 1 else "")
        if not market or not banner:
            continue
        market_map[market] = banner
        if banner not in banner_order:
            banner_order.append(banner)

    workbook.close()
    market_map.update(MARKET_OVERRIDES)
    return market_map, banner_order


def active_banner_order(rows: list[dict], configured_order: list[str]) -> list[str]:
    active = {row["banner"] for row in rows}
    ordered = [banner for banner in configured_order if banner in active]
    ordered.extend(sorted(active - set(ordered)))
    return ordered


def ordered_banner_subset(banners: set[str]) -> list[str]:
    return [banner for banner in BANNER_ORDER if banner in banners]


def map_banner(market: str, description: str, market_map: dict | None = None) -> str | None:
    market = clean(market)
    if market_map is not None:
        return market_map.get(market)
    return None


def infer_planner(*parts: str) -> str:
    text = " ".join(clean(part).upper() for part in parts)
    if "INSTANT" in text:
        return "Instant"
    if "NCOMP" in text or "NESPRESSO" in text:
        return "Nespresso"
    if "TASSIMO" in text:
        return "Tassimo"
    if "KCOMP" in text or "K-CUP" in text or "KCUP" in text:
        return "Single Serve"
    if "R&G" in text or "ROAST" in text or "GROUND" in text:
        return "Roast & Ground"
    if "HOT CHOC" in text or "CAPPUCCINO" in text or "CREAMER" in text:
        return "Hot Chocolate"
    if "SOUP" in text or "CHILI" in text or "HOT BOWL" in text:
        return "Soups and Hot Bowls"
    if "TEA" in text:
        return "Hot Tea"
    if "GRANOLA" in text:
        return "Granola"
    if "SYRUP" in text or "READY TO DRINK" in text or "RTD" in text or "COLD" in text:
        return "Cold Beverage"
    return "Other"


PRODUCT_GROUP_ALIASES = {
    "GRANOLA": "Granola",
    "GRANOLA BAR": "Granola",
    "HOT CHOCOLATE": "Hot Chocolate",
    "HOT CHOC & CAPPUCCINO": "Hot Chocolate",
    "SWEET & CREAMY": "Sweet & Creamy",
    "COLD BEVERAGE": "Cold Beverage",
    "ICED COFFEE & SYRUPS": "Cold Beverage",
    "SYRUPS": "Syrups",
    "INSTANT": "Instant",
    "INSTANT COFFEE": "Instant",
    "NESPRESSO": "Nespresso",
    "NESPRESSO COMPATIBLE": "Nespresso",
    "ROAST & GROUND": "Roast & Ground",
    "SINGLE SERVE": "Single Serve",
    "SINGLE SERVE (K-CUP)": "Single Serve",
    "SOUPS AND HOT BOWLS": "Soups and Hot Bowls",
    "SOUP & CHILI": "Soups and Hot Bowls",
    "CONDENSED SOUP": "Condensed Soup",
    "TASSIMO": "Tassimo",
    "HOT TEA": "Hot Tea",
    "TEA": "Hot Tea",
    "SAUCES": "Sauces",
    "DAIRY": "Dairy",
    "BISCUIT MIXES": "Biscuit Mixes",
    "TIMBITS": "Timbits",
    "OTHER": "Other",
}


def normalized_product_group(value: str) -> str:
    return PRODUCT_GROUP_ALIASES.get(clean(value).upper(), "")


def product_group_label(mpg: str, planner: str, segment: str = "") -> str:
    for value in (planner, segment):
        group = normalized_product_group(value)
        if group:
            return group

    text = f"{mpg} {planner} {segment}".upper()
    if "GRANOLA" in text:
        return "Granola"
    if "HOT CHOC" in text or "CAPPUCCINO" in text or "CREAMER" in text:
        return "Hot Chocolate"
    if "SYRUP" in text or "READY TO DRINK" in text or "RTD" in text or "COLD BEVERAGE" in text:
        return "Cold Beverage"
    if "INSTANT" in text:
        return "Instant"
    if "NCOMP" in text or "NESPRESSO" in text:
        return "Nespresso"
    if "TASSIMO" in text:
        return "Tassimo"
    if "KCOMP" in text or "K-CUP" in text or "KCUP" in text:
        return "Single Serve"
    if "R&G" in text or "ROAST" in text or "GROUND" in text:
        return "Roast & Ground"
    if "SOUP" in text or "CHILI" in text or "HOT BOWL" in text or "CONDENSED" in text:
        return "Soups and Hot Bowls"
    if "TEA" in text:
        return "Hot Tea"
    return "Other"


def display_group_label(group: str) -> str:
    return f"{group} Displays"


def family_key(rec: dict) -> str:
    planner = clean(rec.get("planner", "")).upper()
    pack_text = clean(rec.get("pack_size", "")).upper()
    item_text = clean(rec.get("item", "")).upper()
    text = " ".join(
        clean(rec.get(key, "")).upper()
        for key in ("pack_size", "item", "planner", "segment", "sub_category_1")
    )

    if "INSTANT" in planner or "INSTANT" in pack_text:
        return "instant"
    if "NESPRESSO" in planner or "NCOMP" in pack_text or "NESPRESSO" in text:
        return "nespresso"
    if "TASSIMO" in planner or "TASSIMO" in pack_text or "TASSIMO" in item_text:
        return "tassimo"
    if "HOT CHOCOLATE" in planner or "SWEET" in planner or "HOT CHOC" in pack_text:
        return "hot_chocolate"
    if "SINGLE SERVE" in planner or "KCOMP" in pack_text or "K-CUP" in text or "KCUP" in text:
        return "kcomp"
    if "ROAST" in planner or "R&G" in text or "ROAST" in text or "GROUND" in text:
        return "roast_ground"
    if "SOUP" in planner or "SOUP" in text or "CHILI" in text or "HOT BOWL" in text:
        return "soup"
    if "TEA" in planner or "TEA" in text:
        return "tea"
    if "GRANOLA" in planner or "GRANOLA" in text:
        return "granola"
    if "COLD" in planner or "SYRUP" in text or "READY TO DRINK" in text or "RTD" in text:
        return "cold_beverage"
    return clean(rec.get("planner")) or clean(rec.get("segment")) or "other"


def product_record(row) -> dict:
    pack_size_id = clean(row[6])
    pack_size = clean(row[7])
    item_id = clean(row[8])
    item = clean(row[9])
    demand_review_segment = clean(row[16]) or clean(row[5]) or clean(row[15]) or infer_planner(pack_size, item)
    rec = {
        "line_of_business": clean(row[1]),
        "brand": clean(row[3]),
        "segment": demand_review_segment,
        "source_segment": clean(row[5]),
        "pack_size_id": pack_size_id,
        "pack_size": pack_size,
        "item_id": item_id,
        "item": item,
        "sub_category_1": clean(row[15]),
        "planner": demand_review_segment,
        "lookup_source": "product_master",
    }
    rec["pack"] = parse_pack(pack_size)
    rec["is_display"] = is_display_text(pack_size_id, pack_size, item)
    return rec


def fallback_product_record(product_id: str, product: str) -> dict | None:
    pack = parse_pack(product)
    fallback = CATEGORY_FALLBACKS.get(clean(product_id).upper())
    if not pack and not fallback:
        return None
    if not pack:
        planner = fallback["planner"]
        pack_size = fallback["pack_size"]
        segment = fallback["segment"]
    else:
        planner = infer_planner(product_id, product)
        pack_size = product
        segment = planner
    rec = {
        "line_of_business": "",
        "brand": "",
        "segment": segment,
        "pack_size_id": product_id,
        "pack_size": pack_size,
        "item_id": product_id,
        "item": product,
        "sub_category_1": "",
        "planner": planner,
        "lookup_source": "demand_product_text",
        "pack": pack,
        "is_display": is_display_text(product_id, product),
        "is_unspecified_pack": bool(fallback and not pack),
    }
    return rec


def load_products():
    workbook = load_workbook(PRODUCT_XLSX, read_only=True, data_only=True)
    sheet = workbook["Products"]
    products = []
    item_by_id = {}
    pack_groups = defaultdict(list)

    for row in sheet.iter_rows(min_row=6, values_only=True):
        rec = product_record(row)
        products.append(rec)
        if rec["item_id"]:
            item_by_id[rec["item_id"]] = rec
        if rec["pack_size_id"]:
            pack_groups[rec["pack_size_id"]].append(rec)

    return products, item_by_id, pack_groups


def lookup_product(product_id: str, product: str, item_by_id, pack_groups):
    if product_id in item_by_id:
        return item_by_id[product_id]

    group = pack_groups.get(product_id)
    if group:
        display_product = is_display_text(product_id, product)
        preferred = [
            rec
            for rec in group
            if rec["is_display"] == display_product or is_display_text(product, rec["item"])
        ]
        non_display = [rec for rec in group if not rec["is_display"]]
        return (preferred or non_display or group)[0]

    return fallback_product_record(product_id, product)


def raw_demand_rows(item_by_id, pack_groups, sheet_configs: list[dict]):
    rows = []

    for sheet_config in sheet_configs:
        workbook_path = sheet_config["workbook"]
        workbook = load_workbook(workbook_path, read_only=True, data_only=True)
        sheet_name = sheet_config["name"]
        sheet = workbook[sheet_name]
        year = sheet_config["actual_year"]
        if sheet_config.get("report_date"):
            criteria = workbook["Criteria"]
            if clean(criteria["A14"].value) != str(year) or as_date(criteria["A3"].value) != date.fromisoformat(sheet_config["report_date"]):
                workbook.close()
                raise ValueError(f"{workbook_path.name}: report year/date does not match configured source")
        headers = next(sheet.iter_rows(min_row=6, max_row=6, values_only=True))
        columns = {name: index for index, name in enumerate(headers) if name}
        required = ("Market", "Execution Start", "Execution End", "Description", "Promo ID", "Approval Status", "Promo Status", "Product ID", "Product", "Promotion Type", "Fcst Base Cases", "Fcst Inc Cases", "Fcst Total Cases")
        missing = set(required) - columns.keys()
        if sheet_config.get("allowed_funds") and "Fund Name" not in columns:
            missing.add("Fund Name")
        if missing:
            workbook.close()
            raise ValueError(f"{workbook_path.name}: missing required columns {sorted(missing)}")
        for row_number, row in enumerate(sheet.iter_rows(min_row=7, values_only=True), start=7):
            if not any(value is not None for value in row):
                continue

            def cell(name):
                index = columns.get(name)
                return row[index] if index is not None else None

            product_id = clean(cell("Product ID"))
            product = clean(cell("Product"))
            rec = lookup_product(product_id, product, item_by_id, pack_groups)
            is_display = bool(
                product_id.upper() in MIXED_DRP_COMPONENTS
                or (rec and is_display_text(
                    product_id,
                    product,
                    rec["pack_size_id"],
                    rec["pack_size"],
                    rec["item"],
                ))
            )

            rows.append(
                {
                    "source_workbook": workbook_path.name,
                    "source_sheet": sheet_name,
                    "source_row": row_number,
                    "year": year,
                    "period_key": sheet_config["period_key"],
                    "period_label": sheet_config["label"],
                    "fund_name": clean(cell("Fund Name")),
                    "allowed_funds": sheet_config.get("allowed_funds"),
                    "market": clean(cell("Market")),
                    "contract_start": as_date(cell("Contract Start")),
                    "execution_start": as_date(cell("Execution Start")),
                    "tls_ship_start": as_date(cell("TLS Ship Start")),
                    "contract_end": as_date(cell("Contract End")),
                    "execution_end": as_date(cell("Execution End")),
                    "description": clean(cell("Description")),
                    "promo_id": clean(cell("Promo ID")),
                    "approval_status": clean(cell("Approval Status")),
                    "promo_status": clean(cell("Promo Status")),
                    "product_id": product_id,
                    "product": product,
                    "promotion_type": clean(cell("Promotion Type")),
                    "forecast_base_cases": number(cell("Fcst Base Cases")),
                    "forecast_incremental_cases": number(cell("Fcst Inc Cases")),
                    "forecast_total_cases": number(cell("Fcst Total Cases")),
                    "product_record": rec,
                    "is_display_product": is_display,
                }
            )
        workbook.close()

    return rows


def build_base_pack_lookup(products, demand_rows):
    master_candidates = defaultdict(Counter)
    demand_candidates = defaultdict(Counter)
    pack_size_by_key = {}

    for rec in products:
        if rec["pack"] and not rec["is_display"]:
            key = (family_key(rec), rec["pack"][1])
            master_candidates[key][rec["pack"][0]] += 1
            pack_size_by_key.setdefault((key, rec["pack"][0]), rec["pack_size"])

    for row in demand_rows:
        if clean(row.get("promo_id")).upper() in EXCLUDED_PROMO_IDS:
            continue
        if row.get("allowed_funds") and row["fund_name"] not in row["allowed_funds"]:
            continue
        rec = row["product_record"]
        if not rec or not rec.get("pack") or row["is_display_product"]:
            continue
        key = (family_key(rec), rec["pack"][1])
        demand_candidates[key][rec["pack"][0]] += 1
        pack_size_by_key[(key, rec["pack"][0])] = rec["pack_size"]

    lookup = {}
    for key in set(master_candidates) | set(demand_candidates):
        source = demand_candidates.get(key) or master_candidates.get(key)
        if not source:
            continue
        pack_qty = source.most_common(1)[0][0]
        lookup[key] = {
            "pack_qty": pack_qty,
            "pack_size": pack_size_by_key.get((key, pack_qty), ""),
        }
    return lookup


def display_pack_candidates(row: dict, rec: dict):
    candidates = [
        parse_pack(row["product"]),
        parse_pack(row["product_id"]),
        parse_pack(rec.get("item", "")),
        parse_pack(rec.get("pack_size", "")),
        rec.get("pack"),
    ]
    unique = []
    seen = set()
    for candidate in candidates:
        if not candidate:
            continue
        key = (candidate[0], candidate[1])
        if key in seen:
            continue
        seen.add(key)
        unique.append(candidate)
    return unique


def equivalent_display_units(family: str, unit: str) -> list[str]:
    unit = normalize_unit(unit)
    units = [unit]
    if family == "granola" and unit == "5EA":
        units.append("5/30G")
    return units


def is_hb_mix_display(row: dict, rec: dict) -> bool:
    text = " ".join(
        clean(value).upper()
        for value in (
            row.get("product_id", ""),
            row.get("product", ""),
            rec.get("pack_size_id", ""),
            rec.get("pack_size", ""),
            rec.get("item_id", ""),
            rec.get("item", ""),
        )
    )
    return bool(
        row["is_display_product"]
        and (
            clean(rec.get("pack_size_id", "")).upper().startswith("TDHBMX")
            or "HB MIX" in text
            or "HOT BEVERAGE MIX" in text
            or "HOT CHOC/FV" in text
        )
    )


def hb_mix_display_base(row: dict, rec: dict, candidates: list[tuple[float, str]]):
    if not is_hb_mix_display(row, rec) or not candidates:
        return None

    display_pack = next(
        (candidate for candidate in candidates if normalize_unit(candidate[1]).endswith("EA")),
        candidates[0],
    )
    return {
        "display_pack": display_pack,
        "base": {
            "pack_qty": HB_MIX_BASE_PACK_QTY,
            "pack_size": HB_MIX_BASE_PACK_SIZE,
            "pack_unit": "24EA",
        },
    }


def mixed_drp_components(row: dict):
    if not row["is_display_product"]:
        return None

    product_id = clean(row["product_id"]).upper()
    specs = MIXED_DRP_COMPONENTS.get(product_id)
    if not specs:
        return None

    components = []
    for spec in specs:
        conversion = spec["units"] / spec["case_pack_qty"]
        components.append(
            {
                "base_pack_size": spec["base_pack_size"],
                "product_group": spec["product_group"],
                "conversion": conversion,
                "conversion_note": (
                    f"Mixed DRP split: {format_qty(spec['units'])} "
                    f"{spec['component_label']} units / regular case pack "
                    f"{format_qty(spec['case_pack_qty'])} = {format_qty(conversion)} cases"
                ),
            }
        )
    return components


def month_splits(start: date, end: date):
    if end < start:
        start, end = end, start

    total_days = (end - start).days + 1
    cursor = start
    splits = []
    while cursor <= end:
        last_day = calendar.monthrange(cursor.year, cursor.month)[1]
        month_end = date(cursor.year, cursor.month, last_day)
        segment_end = min(month_end, end)
        days = (segment_end - cursor).days + 1
        splits.append((cursor.month - 1, days / total_days, days, total_days))
        cursor = segment_end + timedelta(days=1)
    return splits


def inventory_movement_splits(ship_start: date, execution_start: date, execution_end: date):
    if ship_start > execution_start:
        build_splits = [(ship_start.month - 1, 1.0, 1, 1)]
        build_rule = "Ship start after execution start; full build assigned to ship-start month"
    else:
        build_splits = month_splits(ship_start, execution_start)
        build_rule = "Build prorated from TLS Ship Start through Execution Start, inclusive"

    return [
        {
            "movement_type": "Build",
            "movement_sign": 1,
            "timing_start": ship_start,
            "timing_end": execution_start if ship_start <= execution_start else ship_start,
            "timing_rule": build_rule,
            "splits": build_splits,
        },
        {
            "movement_type": "Burn",
            "movement_sign": -1,
            "timing_start": execution_start,
            "timing_end": execution_end,
            "timing_rule": "Burn prorated from Execution Start through Execution End, inclusive",
            "splits": month_splits(execution_start, execution_end),
        },
    ]


def round_cases(value: float) -> int:
    if value >= 0:
        return int(math.floor(value + 0.5))
    return int(math.ceil(value - 0.5))


def empty_years():
    return {period: [0.0] * 12 for period in PERIOD_KEYS}


def add_month(values, period_key: str, month_index: int, cases: float):
    values[period_key][month_index] += cases


def row_from_values(label: str, values: dict, is_group: bool = False, is_total: bool = False):
    base_months = [round_cases(value) for value in values["base"]]
    comparison_months = [round_cases(value) for value in values["comparison"]]
    base_total = round_cases(sum(values["base"]))
    comparison_total = round_cases(sum(values["comparison"]))
    return {
        "label": label,
        "is_group": is_group,
        "is_total": is_total,
        "m25": base_months,
        "m26": comparison_months,
        "fy25": base_total,
        "fy26": comparison_total,
        "base_months": base_months,
        "comparison_months": comparison_months,
        "base_total": base_total,
        "comparison_total": comparison_total,
    }


def hierarchy_key(*parts) -> str:
    return "::".join(clean(part).replace("::", ":") for part in parts)


def hierarchy_row(
    label: str,
    values: dict,
    row_type: str,
    depth: int,
    row_key: str,
    parent_key: str | None = None,
    has_children: bool = False,
):
    row = row_from_values(label, values, is_group=row_type == "group")
    row.update(
        {
            "row_type": row_type,
            "depth": depth,
            "row_key": row_key,
            "has_children": has_children,
        }
    )
    if parent_key:
        row["parent_key"] = parent_key
    if row_type == "mpg":
        row["is_mpg"] = True
    elif row_type == "retailer":
        row["is_retailer"] = True
    elif row_type == "promo":
        row["is_promo"] = True
    return row


def promo_label(row: dict) -> str:
    return clean(row.get("promo_id")) or "Unspecified Promo ID"


def add_values(target: dict, source: dict):
    for period in PERIOD_KEYS:
        for index, value in enumerate(source[period]):
            target[period][index] += value


def group_sort_key(group_name: str):
    display_section = 1 if group_name.endswith(" Displays") else 0
    base_name = group_name.removesuffix(" Displays")
    try:
        return (display_section, GROUP_ORDER.index(base_name), group_name)
    except ValueError:
        return (display_section, len(GROUP_ORDER), group_name)


def fy_delta(row: dict) -> int:
    return (row.get("fy26") or 0) - (row.get("fy25") or 0)


def build_product_table(
    rows,
    include_retailer_drilldown: bool = False,
    visible_retailer_banners: set[str] | None = None,
    include_promo_drilldown: bool = False,
):
    group_values = defaultdict(empty_years)
    mpg_values = defaultdict(empty_years)
    retailer_values = defaultdict(empty_years)
    total_values = empty_years()

    for row in rows:
        key = (row["product_group"], row["mpg"])
        retailer_key = (row["product_group"], row["mpg"], row["banner"])
        add_month(group_values[row["product_group"]], row["period_key"], row["month_index"], row["cases"])
        add_month(mpg_values[key], row["period_key"], row["month_index"], row["cases"])
        add_month(retailer_values[retailer_key], row["period_key"], row["month_index"], row["cases"])
        add_month(total_values, row["period_key"], row["month_index"], row["cases"])

    table_rows = []
    display_section_started = False
    for group in sorted(group_values, key=group_sort_key):
        group_key = hierarchy_key("group", group)
        group_row = hierarchy_row(
            group,
            group_values[group],
            "group",
            0,
            group_key,
            has_children=True,
        )
        if group.endswith(" Displays"):
            group_row["is_display_group"] = True
            if not display_section_started:
                group_row["display_section_start"] = True
                display_section_started = True
        table_rows.append(group_row)

        children = sorted(
            (key for key in mpg_values if key[0] == group),
            key=lambda key: key[1],
        )
        for _, mpg in children:
            mpg_key = hierarchy_key("group", group, "mpg", mpg)
            has_mpg_children = include_retailer_drilldown or include_promo_drilldown
            mpg_row = hierarchy_row(
                mpg,
                mpg_values[(group, mpg)],
                "mpg",
                1,
                mpg_key,
                parent_key=group_key,
                has_children=has_mpg_children,
            )
            table_rows.append(mpg_row)

            if include_retailer_drilldown:
                retailer_rows = []
                for _, _, banner in (key for key in retailer_values if key[0] == group and key[1] == mpg):
                    if visible_retailer_banners is not None and banner not in visible_retailer_banners:
                        continue
                    retailer_key = hierarchy_key("group", group, "mpg", mpg, "retailer", banner)
                    retailer_row = hierarchy_row(
                        banner,
                        retailer_values[(group, mpg, banner)],
                        "retailer",
                        2,
                        retailer_key,
                        parent_key=mpg_key,
                        has_children=include_promo_drilldown,
                    )
                    retailer_rows.append((retailer_row, banner, retailer_key))

                for retailer_row, banner, retailer_key in sorted(
                    retailer_rows,
                    key=lambda item: (-fy_delta(item[0]), item[0]["label"]),
                ):
                    table_rows.append(retailer_row)

    total_row = row_from_values("GRAND TOTAL", total_values, is_total=True)
    total_row["row_type"] = "total"
    total_row["depth"] = 0
    table_rows.append(total_row)
    return table_rows


def build_segment_table(
    rows,
    include_retailer_drilldown: bool = False,
    visible_retailer_banners: set[str] | None = None,
    include_promo_drilldown: bool = False,
):
    group_values = defaultdict(empty_years)
    retailer_values = defaultdict(empty_years)
    total_values = empty_years()

    for row in rows:
        retailer_key = (row["product_group"], row["banner"])
        add_month(group_values[row["product_group"]], row["period_key"], row["month_index"], row["cases"])
        add_month(retailer_values[retailer_key], row["period_key"], row["month_index"], row["cases"])
        add_month(total_values, row["period_key"], row["month_index"], row["cases"])

    table_rows = []
    display_section_started = False
    for group in sorted(group_values, key=group_sort_key):
        retailer_rows = []
        group_key = hierarchy_key("group", group)
        if include_retailer_drilldown:
            for _, banner in (key for key in retailer_values if key[0] == group):
                if visible_retailer_banners is not None and banner not in visible_retailer_banners:
                    continue
                retailer_key = hierarchy_key("group", group, "retailer", banner)
                retailer_row = hierarchy_row(
                    banner,
                    retailer_values[(group, banner)],
                    "retailer",
                    1,
                    retailer_key,
                    parent_key=group_key,
                    has_children=include_promo_drilldown,
                )
                retailer_row["parent_level"] = "group"
                retailer_rows.append((retailer_row, banner, retailer_key))

        group_row = hierarchy_row(
            group,
            group_values[group],
            "group",
            0,
            group_key,
            has_children=bool(retailer_rows),
        )
        if group.endswith(" Displays"):
            group_row["is_display_group"] = True
            if not display_section_started:
                group_row["display_section_start"] = True
                display_section_started = True
        table_rows.append(group_row)

        for retailer_row, banner, retailer_key in sorted(
            retailer_rows,
            key=lambda item: (-fy_delta(item[0]), item[0]["label"]),
        ):
            table_rows.append(retailer_row)

    total_row = row_from_values("GRAND TOTAL", total_values, is_total=True)
    total_row["row_type"] = "total"
    total_row["depth"] = 0
    table_rows.append(total_row)
    return table_rows


def values_delta(values: dict) -> float:
    return sum(values["comparison"]) - sum(values["base"])


def has_month_activity(values: dict) -> bool:
    return any(
        abs(value) > 1e-9
        for period in PERIOD_KEYS
        for value in values[period]
    )


def retailer_change_visibility(rows: list[dict]) -> dict:
    retailer_values = defaultdict(empty_years)
    total_values = empty_years()

    for row in rows:
        add_month(retailer_values[row["banner"]], row["period_key"], row["month_index"], row["cases"])
        add_month(total_values, row["period_key"], row["month_index"], row["cases"])

    total_delta = values_delta(total_values)
    threshold = abs(total_delta) * CHANGE_VISIBILITY_THRESHOLD
    active_banners = set(retailer_values)
    significant_banners = {
        banner
        for banner, values in retailer_values.items()
        if threshold > 0 and abs(values_delta(values)) > threshold
    }
    visible_banners = (FOCUS_RETAILER_BANNERS | significant_banners) & active_banners

    return {
        "visible_banners": visible_banners,
        "significant_banners": significant_banners & active_banners,
        "threshold": threshold,
        "total_delta": total_delta,
    }


def build_retailer_rollup(
    rows,
    visible_retailer_banners: set[str] | None = None,
    include_product_drilldown: bool = False,
    include_promo_drilldown: bool = False,
):
    retailer_values = {banner: empty_years() for banner in BANNER_ORDER}
    group_values = defaultdict(empty_years)
    mpg_values = defaultdict(empty_years)
    total_values = empty_years()

    for row in rows:
        add_month(retailer_values[row["banner"]], row["period_key"], row["month_index"], row["cases"])
        if include_product_drilldown:
            group_key = (row["banner"], row["product_group"])
            mpg_key = (row["banner"], row["product_group"], row["mpg"])
            add_month(group_values[group_key], row["period_key"], row["month_index"], row["cases"])
            add_month(mpg_values[mpg_key], row["period_key"], row["month_index"], row["cases"])
        add_month(total_values, row["period_key"], row["month_index"], row["cases"])

    active_banners = [
        banner
        for banner in BANNER_ORDER
        if visible_retailer_banners is None or banner in visible_retailer_banners
        if has_month_activity(retailer_values[banner])
    ]

    if not include_product_drilldown:
        table_rows = [
            row_from_values(banner, retailer_values[banner], is_group=True)
            for banner in active_banners
        ]
    else:
        table_rows = []
        for banner in active_banners:
            retailer_key = hierarchy_key("retailer", banner)
            retailer_row = hierarchy_row(
                banner,
                retailer_values[banner],
                "retailer",
                0,
                retailer_key,
                has_children=True,
            )
            table_rows.append(retailer_row)

            display_section_started = False
            groups = sorted(
                (group for retailer, group in group_values if retailer == banner),
                key=group_sort_key,
            )
            for group in groups:
                group_key = hierarchy_key("retailer", banner, "group", group)
                group_row = hierarchy_row(
                    group,
                    group_values[(banner, group)],
                    "group",
                    1,
                    group_key,
                    parent_key=retailer_key,
                    has_children=True,
                )
                if group.endswith(" Displays"):
                    group_row["is_display_group"] = True
                    if not display_section_started:
                        group_row["display_section_start"] = True
                        display_section_started = True
                table_rows.append(group_row)

                mp_indices = sorted(
                    (
                        mpg
                        for retailer, product_group, mpg in mpg_values
                        if retailer == banner and product_group == group
                    ),
                )
                for mpg in mp_indices:
                    mpg_key = hierarchy_key("retailer", banner, "group", group, "mpg", mpg)
                    mpg_row = hierarchy_row(
                        mpg,
                        mpg_values[(banner, group, mpg)],
                        "mpg",
                        2,
                        mpg_key,
                        parent_key=group_key,
                        has_children=include_promo_drilldown,
                    )
                    table_rows.append(mpg_row)

    total_row = row_from_values("GRAND TOTAL", total_values, is_total=True)
    total_row["row_type"] = "total"
    total_row["depth"] = 0
    table_rows.append(total_row)
    return table_rows, total_values


def build_promo_rows(rows: list[dict]):
    promo_values = defaultdict(empty_years)
    parent_values = defaultdict(empty_years)
    for row in rows:
        key = (row["banner"], row["product_group"], row["mpg"], promo_label(row))
        parent_key = key[:3]
        add_month(promo_values[key], row["period_key"], row["month_index"], row["cases"])
        add_month(parent_values[parent_key], row["period_key"], row["month_index"], row["cases"])

    banner_order = {banner: index for index, banner in enumerate(BANNER_ORDER)}
    promo_rows = []
    for banner, group, mpg, promo_id in sorted(
        promo_values,
        key=lambda key: (
            banner_order.get(key[0], len(banner_order)),
            group_sort_key(key[1]),
            key[2],
            key[3],
        ),
    ):
        row = row_from_values(promo_id, promo_values[(banner, group, mpg, promo_id)])
        row.update(
            {
                "row_type": "promo",
                "is_promo": True,
                "banner": banner,
                "product_group": group,
                "mpg": mpg,
                "promo_id": promo_id,
            }
        )
        promo_rows.append(row)

    rows_by_parent = defaultdict(list)
    for row in promo_rows:
        rows_by_parent[(row["banner"], row["product_group"], row["mpg"])].append(row)

    for parent_key, child_rows in rows_by_parent.items():
        parent_row = row_from_values("", parent_values[parent_key])
        for field in ("m25", "m26"):
            for month_index, target in enumerate(parent_row[field]):
                residual = target - sum(row[field][month_index] for row in child_rows)
                if residual:
                    recipient = max(child_rows, key=lambda row: abs(row[field][month_index]))
                    recipient[field][month_index] += residual
        for field in ("fy25", "fy26"):
            residual = parent_row[field] - sum(row[field] for row in child_rows)
            if residual:
                recipient = max(child_rows, key=lambda row: abs(row[field]))
                recipient[field] += residual

        for row in child_rows:
            row["base_months"] = row["m25"]
            row["comparison_months"] = row["m26"]
            row["base_total"] = row["fy25"]
            row["comparison_total"] = row["fy26"]
    return promo_rows


def conversion_for_row(row: dict, base_lookup: dict):
    rec = row["product_record"]
    unit_type = "CASE"
    conversion = 1.0
    base_pack_size = rec["pack_size"]
    conversion_note = "Reported as regular cases"
    display_pack = None
    base = None
    components = None

    if row["is_display_product"]:
        unit_type = "DRP"
        components = mixed_drp_components(row)
        if components:
            conversion = sum(component["conversion"] for component in components)
            base_pack_size = components[0]["base_pack_size"]
            conversion_note = "; ".join(component["conversion_note"] for component in components)
        else:
            candidates = display_pack_candidates(row, rec)
            hb_mix_base = hb_mix_display_base(row, rec, candidates)
            if hb_mix_base:
                display_pack = hb_mix_base["display_pack"]
                base = hb_mix_base["base"]
            else:
                for candidate in candidates:
                    family = family_key(rec)
                    for unit in equivalent_display_units(family, candidate[1]):
                        key = (family, unit)
                        if key in base_lookup:
                            display_pack = candidate
                            base = base_lookup[key]
                            break
                    if base:
                        break
                if display_pack is None and candidates:
                    display_pack = candidates[0]
                    base = base_lookup.get((family_key(rec), display_pack[1]))

            if display_pack and base:
                conversion = display_pack[0] / base["pack_qty"]
                base_pack_size = base["pack_size"] or rec["pack_size"]
                base_unit = base.get("pack_unit", display_pack[1])
                conversion_note = (
                    f"Display pack {format_qty(display_pack[0])}/{display_pack[1]} "
                    f"converted to regular case pack {format_qty(base['pack_qty'])}/{base_unit}"
                )
            else:
                conversion_note = "Display product without matching regular pack; left as reported cases"

    if not components:
        components = [
            {
                "base_pack_size": base_pack_size,
                "product_group": "",
                "conversion": conversion,
                "conversion_note": conversion_note,
            }
        ]

    return {
        "unit_type": unit_type,
        "conversion": conversion,
        "base_pack_size": base_pack_size,
        "conversion_note": conversion_note,
        "components": components,
        "display_pack_qty": "" if display_pack is None else display_pack[0],
        "display_pack_unit": "" if display_pack is None else display_pack[1],
    }


def build_dashboard_from_rows(rows: list[dict]):
    rollup_rows = [
        row
        for row in rows
        if row["banner"] not in ROLLUP_EXCLUDED_BANNERS
    ]
    visibility = retailer_change_visibility(rollup_rows)
    visible_rollup_banners = visibility["visible_banners"]
    rollup_ret, total_values = build_retailer_rollup(
        rollup_rows,
        visible_rollup_banners,
        include_product_drilldown=True,
        include_promo_drilldown=True,
    )
    all_retailer_totals, _ = build_retailer_rollup(rows)
    stats = build_stats(total_values)
    stats["banners"] = len({row["banner"] for row in rollup_rows})
    return {
        "rollup_ret": rollup_ret,
        "rollup_grp": build_product_table(
            rollup_rows,
            include_retailer_drilldown=True,
            visible_retailer_banners=visible_rollup_banners,
            include_promo_drilldown=True,
        ),
        "rollup_segment": build_segment_table(
            rollup_rows,
            include_retailer_drilldown=True,
            visible_retailer_banners=visible_rollup_banners,
            include_promo_drilldown=True,
        ),
        "retailer_totals": [
            row
            for row in all_retailer_totals
            if not row.get("is_total")
        ],
        "retailers": {
            banner: build_product_table(
                [row for row in rows if row["banner"] == banner],
                include_promo_drilldown=True,
            )
            for banner in BANNER_ORDER
        },
        "promo_rows": build_promo_rows(rows),
        "visible_retailer_banners": ordered_banner_subset(visible_rollup_banners),
        "significant_retailer_banners": ordered_banner_subset(visibility["significant_banners"]),
        "change_visibility_threshold_cases": round_cases(visibility["threshold"]),
        "change_visibility_total_delta_cases": round_cases(visibility["total_delta"]),
        "stats": stats,
        "non_mulo": build_non_mulo_dashboard_from_rows(rows),
    }


def build_inventory_dashboard_from_rows(rows: list[dict], visible_retailer_banners: set[str]):
    rollup_rows = [
        row
        for row in rows
        if row["banner"] not in ROLLUP_EXCLUDED_BANNERS
    ]
    rollup_ret, total_values = build_retailer_rollup(
        rollup_rows,
        visible_retailer_banners,
        include_product_drilldown=True,
        include_promo_drilldown=True,
    )
    stats = build_stats(total_values)
    stats["banners"] = len({row["banner"] for row in rollup_rows})
    return {
        "rollup_ret": rollup_ret,
        "rollup_grp": build_product_table(
            rollup_rows,
            include_retailer_drilldown=True,
            visible_retailer_banners=visible_retailer_banners,
            include_promo_drilldown=True,
        ),
        "rollup_segment": build_segment_table(
            rollup_rows,
            include_retailer_drilldown=True,
            visible_retailer_banners=visible_retailer_banners,
            include_promo_drilldown=True,
        ),
        "promo_rows": build_promo_rows(rollup_rows),
        "visible_retailer_banners": ordered_banner_subset(visible_retailer_banners),
        "stats": stats,
    }


def build_non_mulo_dashboard_from_rows(rows: list[dict]):
    scoped_rows = [
        row
        for row in rows
        if row["banner"] in NON_MULO_BANNERS
    ]
    active_banners = {row["banner"] for row in scoped_rows}
    visible_banners = NON_MULO_BANNERS & active_banners
    rollup_ret, total_values = build_retailer_rollup(
        scoped_rows,
        visible_banners,
        include_product_drilldown=True,
        include_promo_drilldown=True,
    )
    stats = build_stats(total_values)
    stats["banners"] = len(active_banners)
    return {
        "rollup_ret": rollup_ret,
        "rollup_grp": build_product_table(
            scoped_rows,
            include_retailer_drilldown=True,
            visible_retailer_banners=visible_banners,
            include_promo_drilldown=True,
        ),
        "rollup_segment": build_segment_table(
            scoped_rows,
            include_retailer_drilldown=True,
            visible_retailer_banners=visible_banners,
            include_promo_drilldown=True,
        ),
        "visible_retailer_banners": ordered_banner_subset(visible_banners),
        "stats": stats,
    }


def transform_comparison(comparison_key: str, config: dict, demand_rows: list[dict], base_lookup: dict, market_map: dict):
    mode_rows = {mode: [] for mode in DATA_MODES}
    inventory_mode_rows = {mode: [] for mode in DATA_MODES}
    detail_rows = []
    inventory_detail_rows = []
    included_split_keys = set()
    included_source_rows = set()
    inventory_source_rows = set()
    inventory_missing_ship_start_rows = set()
    inventory_ship_after_execution_rows = set()
    excluded_rows = []
    display_audit = {}

    for row in demand_rows:
        year = row["year"]
        banner = map_banner(row["market"], row["description"], market_map)
        rec = row["product_record"]
        reason = None

        if row["promo_id"].upper() in EXCLUDED_PROMO_IDS:
            reason = "Promo explicitly excluded by user"
        elif row.get("allowed_funds") and row["fund_name"] not in row["allowed_funds"]:
            reason = "Fund outside dashboard methodology"
        elif row["promo_status"] not in STATUS_BY_YEAR[year]:
            reason = "Promo status outside dashboard methodology"
        elif row["forecast_incremental_cases"] <= 0:
            reason = "Fcst Inc Cases is not positive"
        elif not banner:
            reason = "Market is outside the supplied market list"
        elif banner in SITE_EXCLUDED_BANNERS:
            reason = "Retailer is excluded from this dashboard"
        elif not rec or (not rec.get("pack") and not rec.get("is_unspecified_pack")):
            reason = "Product cannot be mapped to an MPG pack size"
        elif not row["execution_start"] or not row["execution_end"]:
            reason = "Missing execution start or end date"

        if reason:
            excluded_rows.append(excluded_row(row, banner, reason, comparison_key))
            continue

        conversion = conversion_for_row(row, base_lookup)
        blended_components = []
        for component in conversion["components"]:
            blended_mpg = pretty_pack_size(component["base_pack_size"])
            blended_product_group = component.get("product_group") or product_group_label(
                blended_mpg,
                rec["planner"],
                rec["segment"],
            )
            blended_components.append(
                {
                    "product_group": blended_product_group,
                    "mpg": blended_mpg,
                    "conversion": component["conversion"],
                    "conversion_note": component["conversion_note"],
                }
            )
        separate_mpg = pretty_pack_size(rec["pack_size"])
        separate_product_group = product_group_label(separate_mpg, rec["planner"], rec["segment"])
        source_cases = row["forecast_incremental_cases"]

        if conversion["unit_type"] == "DRP":
            separate_product_group = display_group_label(separate_product_group)

        if conversion["unit_type"] == "DRP":
            for component in blended_components:
                converted = "without matching regular pack" not in component["conversion_note"]
                audit_key = (
                    comparison_key,
                    row["product_id"],
                    row["product"],
                    component["mpg"],
                    separate_mpg,
                    component["conversion"],
                    component["conversion_note"],
                )
                display_audit[audit_key] = {
                    "comparison_key": comparison_key,
                    "product_id": row["product_id"],
                    "product": row["product"],
                    "blended_mpg": component["mpg"],
                    "separate_mpg": separate_mpg,
                    "blended_product_group": component["product_group"],
                    "separate_product_group": separate_product_group,
                    "cases_per_display": round(component["conversion"], 6),
                    "converted": "yes" if converted else "no",
                    "conversion_note": component["conversion_note"],
                }

        mode_definitions = [
            {
                "data_mode": "blended",
                "product_group": component["product_group"],
                "mpg": component["mpg"],
                "mode_cases": source_cases * component["conversion"],
                "cases_per_display": component["conversion"],
                "converted_fcst_inc_cases": source_cases * component["conversion"],
                "conversion_note": component["conversion_note"],
            }
            for component in blended_components
        ]
        mode_definitions.append(
            {
                "data_mode": "separate",
                "product_group": separate_product_group,
                "mpg": separate_mpg,
                "mode_cases": source_cases,
                "cases_per_display": conversion["conversion"],
                "converted_fcst_inc_cases": source_cases * conversion["conversion"],
                "conversion_note": conversion["conversion_note"],
            }
        )

        for month_index, weight, split_days, total_days in month_splits(row["execution_start"], row["execution_end"]):
            included_split_keys.add((row["source_workbook"], row["source_sheet"], row["source_row"], month_index))
            included_source_rows.add((row["source_workbook"], row["source_sheet"], row["source_row"]))
            for mode_definition in mode_definitions:
                data_mode = mode_definition["data_mode"]
                product_group = mode_definition["product_group"]
                mpg = mode_definition["mpg"]
                mode_cases = mode_definition["mode_cases"]
                month_cases = mode_cases * weight
                mode_rows[data_mode].append(
                    {
                        "banner": banner,
                        "market": row["market"],
                        "year": year,
                        "period_key": row["period_key"],
                        "period_label": row["period_label"],
                        "month": MONTHS[month_index],
                        "month_index": month_index,
                        "product_group": product_group,
                        "mpg": mpg,
                        "promo_id": promo_label(row),
                        "cases": month_cases,
                    }
                )
                detail_rows.append({
                    "comparison_key": comparison_key,
                    "data_mode": data_mode,
                    "banner": banner,
                    "market": row["market"],
                    "year": year,
                    "period": row["period_label"],
                    "month": MONTHS[month_index],
                    "product_group": product_group,
                    "mpg": mpg,
                    "product_id": row["product_id"],
                    "product": row["product"],
                    "promo_id": row["promo_id"],
                    "promo_status": row["promo_status"],
                    "promotion_type": row["promotion_type"],
                    "execution_start": row["execution_start"].isoformat(),
                    "execution_end": row["execution_end"].isoformat(),
                    "source_fcst_inc_cases": round(source_cases, 6),
                    "unit_type": conversion["unit_type"],
                    "cases_per_display": "" if conversion["unit_type"] == "CASE" else round(mode_definition["cases_per_display"], 6),
                    "converted_fcst_inc_cases": round(mode_definition["converted_fcst_inc_cases"], 6),
                    "mode_fcst_inc_cases": round(mode_cases, 6),
                    "prorate_weight": round(weight, 8),
                    "execution_days_in_month": split_days,
                    "execution_days_total": total_days,
                    "month_cases": round(month_cases, 6),
                    "source_workbook": row["source_workbook"],
                    "source_sheet": row["source_sheet"],
                    "source_row": row["source_row"],
                    "conversion_note": mode_definition["conversion_note"],
                })

        if not row["tls_ship_start"]:
            inventory_missing_ship_start_rows.add(
                (row["source_workbook"], row["source_sheet"], row["source_row"])
            )
            continue

        inventory_source_key = (row["source_workbook"], row["source_sheet"], row["source_row"])
        inventory_source_rows.add(inventory_source_key)
        if row["tls_ship_start"] > row["execution_start"]:
            inventory_ship_after_execution_rows.add(inventory_source_key)

        for movement in inventory_movement_splits(
            row["tls_ship_start"],
            row["execution_start"],
            row["execution_end"],
        ):
            for month_index, weight, split_days, total_days in movement["splits"]:
                for mode_definition in mode_definitions:
                    data_mode = mode_definition["data_mode"]
                    mode_cases = mode_definition["mode_cases"]
                    month_cases = mode_cases * weight * movement["movement_sign"]
                    inventory_mode_rows[data_mode].append(
                        {
                            "banner": banner,
                            "market": row["market"],
                            "year": year,
                            "period_key": row["period_key"],
                            "period_label": row["period_label"],
                            "month": MONTHS[month_index],
                            "month_index": month_index,
                            "product_group": mode_definition["product_group"],
                            "mpg": mode_definition["mpg"],
                            "promo_id": promo_label(row),
                            "cases": month_cases,
                        }
                    )
                    inventory_detail_rows.append({
                        "comparison_key": comparison_key,
                        "data_mode": data_mode,
                        "banner": banner,
                        "market": row["market"],
                        "year": year,
                        "period": row["period_label"],
                        "month": MONTHS[month_index],
                        "product_group": mode_definition["product_group"],
                        "mpg": mode_definition["mpg"],
                        "product_id": row["product_id"],
                        "product": row["product"],
                        "promo_id": row["promo_id"],
                        "promo_status": row["promo_status"],
                        "movement_type": movement["movement_type"],
                        "movement_sign": movement["movement_sign"],
                        "tls_ship_start": row["tls_ship_start"].isoformat(),
                        "execution_start": row["execution_start"].isoformat(),
                        "execution_end": row["execution_end"].isoformat(),
                        "timing_start": movement["timing_start"].isoformat(),
                        "timing_end": movement["timing_end"].isoformat(),
                        "source_fcst_inc_cases": round(source_cases, 6),
                        "unit_type": conversion["unit_type"],
                        "cases_per_display": "" if conversion["unit_type"] == "CASE" else round(mode_definition["cases_per_display"], 6),
                        "converted_fcst_inc_cases": round(mode_definition["converted_fcst_inc_cases"], 6),
                        "mode_fcst_inc_cases": round(mode_cases, 6),
                        "prorate_weight": round(weight, 8),
                        "movement_days_in_month": split_days,
                        "movement_days_total": total_days,
                        "month_cases": round(month_cases, 6),
                        "timing_rule": movement["timing_rule"],
                        "source_workbook": row["source_workbook"],
                        "source_sheet": row["source_sheet"],
                        "source_row": row["source_row"],
                        "conversion_note": mode_definition["conversion_note"],
                    })

    return {
        "mode_rows": mode_rows,
        "inventory_mode_rows": inventory_mode_rows,
        "detail_rows": detail_rows,
        "inventory_detail_rows": inventory_detail_rows,
        "excluded_rows": excluded_rows,
        "display_audit": display_audit,
        "included_split_keys": included_split_keys,
        "included_source_rows": included_source_rows,
        "inventory_source_rows": inventory_source_rows,
        "inventory_missing_ship_start_rows": inventory_missing_ship_start_rows,
        "inventory_ship_after_execution_rows": inventory_ship_after_execution_rows,
        "source_rows_read": len(demand_rows),
        "workbooks": list(dict.fromkeys(sheet["workbook"].name for sheet in config["sheets"])),
    }


def comparison_summary(config: dict, transformed: dict, dashboard_modes: dict):
    display_audit = transformed["display_audit"]
    source_workbooks = list(dict.fromkeys(sheet["workbook"].name for sheet in config["sheets"]))
    return {
        "source_workbook": " + ".join(source_workbooks),
        "source_workbooks": source_workbooks,
        "periods": [
            {
                "source_workbook": sheet["workbook"].name,
                "sheet": sheet["name"],
                "label": sheet["label"],
                "actual_year": sheet["actual_year"],
                "status_filter": sorted(STATUS_BY_YEAR[sheet["actual_year"]]),
                "fund_filter": list(sheet.get("allowed_funds") or PROMO_FUNDS),
            }
            for sheet in config["sheets"]
        ],
        "period_labels": config["period_labels"],
        "source_rows_read": transformed["source_rows_read"],
        "included_source_month_rows": len(transformed["included_split_keys"]),
        "included_source_rows": len(transformed["included_source_rows"]),
        "excluded_rows": len(transformed["excluded_rows"]),
        "display_products_reviewed": len(display_audit),
        "display_products_converted": sum(1 for row in display_audit.values() if row["converted"] == "yes"),
        "unconverted_display_products": sum(1 for row in display_audit.values() if row["converted"] == "no"),
        "detail_rows": len(transformed["detail_rows"]),
        "inventory_detail_rows": len(transformed["inventory_detail_rows"]),
        "inventory_source_rows": len(transformed["inventory_source_rows"]),
        "inventory_missing_ship_start_rows": len(transformed["inventory_missing_ship_start_rows"]),
        "inventory_ship_after_execution_rows": len(transformed["inventory_ship_after_execution_rows"]),
        "mode_totals": {
            mode: data["stats"]
            for mode, data in dashboard_modes.items()
        },
    }


def build_outputs(dashboard_year=2026):
    global BANNER_ORDER

    comparison_configs = COMPARISON_CONFIGS_BY_YEAR[dashboard_year]
    paths = output_paths(dashboard_year)
    market_map, configured_banner_order = load_market_map()
    products, item_by_id, pack_groups = load_products()
    demand_rows_by_comparison = {
        key: raw_demand_rows(item_by_id, pack_groups, config["sheets"])
        for key, config in comparison_configs.items()
    }
    all_demand_rows = [
        row
        for demand_rows in demand_rows_by_comparison.values()
        for row in demand_rows
    ]
    # Share case-pack denominators with 2026 so its volumes reconcile across pages.
    conversion_rows = all_demand_rows if dashboard_year == 2026 else [
        row
        for config in COMPARISON_CONFIGS.values()
        for row in raw_demand_rows(item_by_id, pack_groups, config["sheets"])
    ]
    base_lookup = build_base_pack_lookup(products, conversion_rows)

    transformed = {
        key: transform_comparison(key, config, demand_rows_by_comparison[key], base_lookup, market_map)
        for key, config in comparison_configs.items()
    }

    BANNER_ORDER = active_banner_order(
        [
            row
            for result in transformed.values()
            for rows in result["mode_rows"].values()
            for row in rows
        ],
        configured_banner_order,
    )

    comparison_dashboards = {}
    comparison_summaries = {}
    for key, config in comparison_configs.items():
        dashboard_modes = {
            mode: build_dashboard_from_rows(rows)
            for mode, rows in transformed[key]["mode_rows"].items()
        }
        for mode, data in dashboard_modes.items():
            data["inventory"] = build_inventory_dashboard_from_rows(
                transformed[key]["inventory_mode_rows"][mode],
                set(data["visible_retailer_banners"]),
            )
        comparison_visible_banners = set(SPECIAL_RETAILER_TAB_BANNERS) & set(BANNER_ORDER)
        for data in dashboard_modes.values():
            comparison_visible_banners.update(data["visible_retailer_banners"])
        legacy_blended = {
            field: value
            for field, value in dashboard_modes["blended"].items()
            if field not in {"promo_rows", "inventory"}
        }
        comparison_dashboards[key] = {
            "available": True,
            "label": config["label"],
            "period_labels": config["period_labels"],
            "mode_labels": DATA_MODES,
            "banner_order": ordered_banner_subset(comparison_visible_banners),
            "modes": dashboard_modes,
            **legacy_blended,
        }
        comparison_summaries[key] = comparison_summary(config, transformed[key], dashboard_modes)

    if "mom" not in comparison_dashboards:
        reason = "First 2027 pull: November is the baseline. MoM starts with the next monthly pull."
        comparison_dashboards["mom"] = {
            "label": "MoM", "available": False, "reason": reason,
            "period_labels": {"base": "Previous pull", "comparison": "November"},
            "modes": {}, "banner_order": [],
        }
        comparison_summaries["mom"] = {"available": False, "reason": reason}

    yoy_dashboard = comparison_dashboards["yoy"]
    yoy_summary = comparison_summaries["yoy"]
    visible_tab_banners = set(SPECIAL_RETAILER_TAB_BANNERS) & set(BANNER_ORDER)
    for comparison in comparison_dashboards.values():
        visible_tab_banners.update(comparison["banner_order"])
    visible_banner_order = ordered_banner_subset(visible_tab_banners)
    legacy_yoy_modes = {
        mode: {
            field: value
            for field, value in data.items()
            if field not in {"promo_rows", "inventory"}
        }
        for mode, data in yoy_dashboard["modes"].items()
    }
    dashboard = {
        "banner_order": visible_banner_order,
        "all_banner_order": BANNER_ORDER,
        "default_mode": "blended",
        "mode_labels": DATA_MODES,
        "comparisons": comparison_dashboards,
        "modes": legacy_yoy_modes,
        **legacy_yoy_modes["blended"],
    }

    yoy_sources = comparison_configs["yoy"]["sheets"]
    mom_sources = comparison_configs.get("mom", {}).get("sheets", [])
    summary = {
        "dashboard_year": dashboard_year,
        "refresh_month": "December",
        "refresh_date": REFRESH_DATE,
        "generated_from": {
            "demand_workbook": " + ".join(sheet["workbook"].name for sheet in yoy_sources),
            "yoy_workbook": " + ".join(sheet["workbook"].name for sheet in yoy_sources),
            **{f"yoy_{sheet['actual_year']}_workbook": sheet["workbook"].name for sheet in yoy_sources},
            "mom_workbook": " + ".join(f"{sheet['workbook'].name} ({sheet['label']})" for sheet in mom_sources) or "Not available - first pull",
            **{f"mom_{sheet['label'].lower()}_workbook": sheet["workbook"].name for sheet in mom_sources},
            "product_workbook": PRODUCT_XLSX.name,
            "market_workbook": MARKET_XLSX.name,
        },
        "methodology": {
            "volume_source": "Product-level Fcst Inc Cases",
            "row_filter": "Fcst Inc Cases > 0",
            "fund_filter": list(PROMO_FUNDS),
            "date_method": "Execution Start through Execution End, prorated by inclusive execution days per calendar month",
            "inventory_method": "Inventory build is positive and prorated from TLS Ship Start through Execution Start, inclusive; inventory burn is the same volume negative and prorated from Execution Start through Execution End, inclusive; if TLS Ship Start is after Execution Start, the full build is assigned to the TLS Ship Start month",
            "year_status_filter": {
                str(sheet["actual_year"]): sorted(STATUS_BY_YEAR[sheet["actual_year"]])
                for sheet in yoy_sources
            },
            "display_method": "Toggleable: blended mode converts display/DRP/PDQ pack sizes to equivalent regular cases; separate mode keeps display/DRP rows separate and counts each as 1 case",
            "product_level": "Product group is sourced from Product List column Q (Demand Review Planner); MPG pack-size level combines individual flavours",
            "banner_scope": BANNER_ORDER,
            "visible_banner_tabs": visible_banner_order,
            "market_mapping": "Retailer/customer names are mapped from Market List.xlsx",
            "market_overrides": MARKET_OVERRIDES,
            "mom_comparison": f"{comparison_configs['mom']['period_labels']['comparison']} pull versus the {comparison_configs['mom']['period_labels']['base']} pull previously in the site; the same product, market, status, date, and display-conversion methodology applies" if mom_sources else comparison_dashboards["mom"]["reason"],
            "site_excluded_banners": sorted(SITE_EXCLUDED_BANNERS),
            "excluded_promo_ids": sorted(EXCLUDED_PROMO_IDS),
            "rollup_excluded_banners": sorted(ROLLUP_EXCLUDED_BANNERS),
            "retailer_visibility_rule": f"Show focus retailers plus retailers whose absolute change is greater than {CHANGE_VISIBILITY_THRESHOLD:.0%} of the total absolute change for the active comparison and display mode",
            "focus_retailer_banners": sorted(FOCUS_RETAILER_BANNERS),
            "special_retailer_tabs": sorted(SPECIAL_RETAILER_TAB_BANNERS),
            "non_mulo_banners": sorted(NON_MULO_BANNERS),
        },
        "comparisons": comparison_summaries,
        "source_rows_read": yoy_summary["source_rows_read"],
        "data_modes": DATA_MODES,
        "included_source_month_rows": yoy_summary["included_source_month_rows"],
        "included_source_rows": yoy_summary["included_source_rows"],
        "excluded_rows": yoy_summary["excluded_rows"],
        "display_products_reviewed": yoy_summary["display_products_reviewed"],
        "display_products_converted": yoy_summary["display_products_converted"],
        "unconverted_display_products": yoy_summary["unconverted_display_products"],
        "detail_rows": yoy_summary["detail_rows"],
        "mode_totals": yoy_summary["mode_totals"],
        f"total_cases_{dashboard_year - 1}": yoy_dashboard["modes"]["blended"]["stats"]["fy25"],
        f"total_cases_{dashboard_year}": yoy_dashboard["modes"]["blended"]["stats"]["fy26"],
        "delta_cases": yoy_dashboard["modes"]["blended"]["stats"]["delta"],
        "delta_pct": yoy_dashboard["modes"]["blended"]["stats"]["delta_pct"],
    }

    paths["folder"].mkdir(parents=True, exist_ok=True)
    paths["public"].parent.mkdir(parents=True, exist_ok=True)
    paths["public"].write_text(
        json.dumps({"MONTHS": MONTHS, "RAW": dashboard, "META": summary}, separators=(",", ":")),
        encoding="utf-8",
    )
    paths["dashboard"].write_text(json.dumps(dashboard, separators=(",", ":")), encoding="utf-8")
    paths["mom_dashboard"].write_text(
        json.dumps(comparison_dashboards["mom"], separators=(",", ":")),
        encoding="utf-8",
    )
    paths["summary"].write_text(json.dumps(summary, indent=2), encoding="utf-8")
    if dashboard_year == 2026:
        OUTPUT_MODULE.write_text(module_text(dashboard, summary), encoding="utf-8")

    for key, result in transformed.items():
        write_csv(paths["folder"] / f"promo-{key}-detail.csv", detail_fieldnames(), result["detail_rows"])
        write_csv(paths["folder"] / f"promo-{key}-inventory-detail.csv", inventory_detail_fieldnames(), result["inventory_detail_rows"])
        write_csv(paths["folder"] / f"promo-{key}-excluded-rows.csv", excluded_fieldnames(), result["excluded_rows"])
    all_display_audit = [
        row
        for result in transformed.values()
        for row in result["display_audit"].values()
    ]
    write_csv(
        paths["displays"],
        [
            "comparison_key",
            "product_id",
            "product",
            "blended_product_group",
            "blended_mpg",
            "separate_product_group",
            "separate_mpg",
            "cases_per_display",
            "converted",
            "conversion_note",
        ],
        sorted(all_display_audit, key=lambda row: (row["comparison_key"], row["blended_product_group"], row["blended_mpg"], row["product_id"])),
    )

    return summary


def build_stats(total_values: dict):
    base_total = round_cases(sum(total_values["base"]))
    comparison_total = round_cases(sum(total_values["comparison"]))
    delta = comparison_total - base_total
    delta_pct = round((delta / abs(base_total)) * 100, 1) if base_total else None
    return {
        "fy25": base_total,
        "fy26": comparison_total,
        "base_total": base_total,
        "comparison_total": comparison_total,
        "delta": delta,
        "delta_pct": delta_pct,
        "banners": len(BANNER_ORDER),
    }


def module_text(dashboard: dict, summary: dict) -> str:
    return (
        "// Generated by scripts/build_dashboard_data.py. Do not edit by hand.\n"
        "export const DASHBOARD_DATA_URL = \"/data/promo-dashboard-data.json\";\n"
    )


def excluded_row(row: dict, banner: str | None, reason: str, comparison_key: str):
    return {
        "comparison_key": comparison_key,
        "reason": reason,
        "banner": banner or "",
        "market": row["market"],
        "year": row["year"],
        "period": row["period_label"],
        "product_id": row["product_id"],
        "product": row["product"],
        "promo_id": row["promo_id"],
        "promo_status": row["promo_status"],
        "fund_name": row.get("fund_name", ""),
        "forecast_incremental_cases": row["forecast_incremental_cases"],
        "execution_start": "" if not row["execution_start"] else row["execution_start"].isoformat(),
        "execution_end": "" if not row["execution_end"] else row["execution_end"].isoformat(),
        "source_workbook": row["source_workbook"],
        "source_sheet": row["source_sheet"],
        "source_row": row["source_row"],
        "description": row["description"],
    }


def detail_fieldnames():
    return [
        "comparison_key",
        "data_mode",
        "banner",
        "market",
        "year",
        "period",
        "month",
        "product_group",
        "mpg",
        "product_id",
        "product",
        "promo_id",
        "promo_status",
        "promotion_type",
        "execution_start",
        "execution_end",
        "source_fcst_inc_cases",
        "unit_type",
        "cases_per_display",
        "converted_fcst_inc_cases",
        "mode_fcst_inc_cases",
        "prorate_weight",
        "execution_days_in_month",
        "execution_days_total",
        "month_cases",
        "source_workbook",
        "source_sheet",
        "source_row",
        "conversion_note",
    ]


def inventory_detail_fieldnames():
    return [
        "comparison_key",
        "data_mode",
        "banner",
        "market",
        "year",
        "period",
        "month",
        "product_group",
        "mpg",
        "product_id",
        "product",
        "promo_id",
        "promo_status",
        "movement_type",
        "movement_sign",
        "tls_ship_start",
        "execution_start",
        "execution_end",
        "timing_start",
        "timing_end",
        "source_fcst_inc_cases",
        "unit_type",
        "cases_per_display",
        "converted_fcst_inc_cases",
        "mode_fcst_inc_cases",
        "prorate_weight",
        "movement_days_in_month",
        "movement_days_total",
        "month_cases",
        "timing_rule",
        "source_workbook",
        "source_sheet",
        "source_row",
        "conversion_note",
    ]


def excluded_fieldnames():
    return [
        "comparison_key",
        "reason",
        "banner",
        "market",
        "year",
        "period",
        "product_id",
        "product",
        "promo_id",
        "promo_status",
        "fund_name",
        "forecast_incremental_cases",
        "execution_start",
        "execution_end",
        "source_workbook",
        "source_sheet",
        "source_row",
        "description",
    ]


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    print(json.dumps({str(year): build_outputs(year)["mode_totals"] for year in COMPARISON_CONFIGS_BY_YEAR}, indent=2))
