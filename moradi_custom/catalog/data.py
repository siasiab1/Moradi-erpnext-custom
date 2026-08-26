from __future__ import annotations

import math
import unicodedata
from collections import defaultdict
from typing import Any

import frappe
from frappe import _
from frappe.utils import cint, flt, strip_html

from moradi_custom.catalog.config import DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE, get_public_warehouse

PUBLIC_ITEM_FIELDS = (
    "item_code",
    "item_name",
    "item_name_fa",
    "item_group",
    "item_group_name",
    "item_group_name_fa",
    "brand",
    "brand_name_fa",
    "image",
    "description",
    "stock_uom",
    "uoms",
    "packaging",
    "availability",
)

PERSIAN_ITEM_FIELD = "custom_item_name_fa"
PERSIAN_ITEM_GROUP_FIELD = "custom_item_group_name_fa"
PERSIAN_BRAND_FIELD = "custom_brand_name_fa"

SORT_OPTIONS = {
    "name_asc": "item_name asc, item_code asc",
    "name_desc": "item_name desc, item_code asc",
    "code": "item_code asc",
    "category": "item_name asc, item_code asc",
}


def available_quantity(actual_qty: Any, reserved_qty: Any, reserved_stock: Any) -> float:
    return flt(actual_qty) - flt(reserved_qty) - flt(reserved_stock)


def _positive_int(value: Any, default: int, maximum: int | None = None) -> int:
    parsed = cint(value) or default
    parsed = max(1, parsed)
    return min(parsed, maximum) if maximum else parsed


def _base_item_filters() -> dict[str, Any]:
    return {"disabled": 0, "is_sales_item": 1, "has_variants": 0}


def _category_names(item_group: str | None) -> list[str] | None:
    if not item_group:
        return None
    bounds = frappe.db.get_value("Item Group", item_group, ["lft", "rgt"], as_dict=True)
    if not bounds:
        return []
    return frappe.get_all(
        "Item Group",
        filters={"lft": [">=", bounds.lft], "rgt": ["<=", bounds.rgt]},
        pluck="name",
        limit_page_length=0,
    )


def _candidate_rows(
    *, search: str, item_group: str | None, brand: str | None, sort: str
) -> list[dict[str, Any]]:
    search = unicodedata.normalize("NFC", search or "").strip()
    filters = _base_item_filters()
    if brand:
        filters["brand"] = brand
    if item_group:
        filters["item_group"] = ["in", _category_names(item_group) or [""]]

    or_filters = None
    if search:
        escaped = search.replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        or_filters = {
            "item_code": ["like", pattern],
            "item_name": ["like", pattern],
            PERSIAN_ITEM_FIELD: ["like", pattern],
            "brand": ["like", pattern],
            "item_group": ["like", pattern],
        }

    rows = frappe.get_all(
        "Item",
        filters=filters,
        or_filters=or_filters,
        fields=["name", "item_code", "item_name", "item_group", "stock_uom"],
        order_by=SORT_OPTIONS.get(sort, SORT_OPTIONS["name_asc"]),
        limit_page_length=0,
    )
    if sort == "category" and rows:
        group_names = sorted({row.item_group for row in rows if row.item_group})
        group_order = {
            row.name: cint(row.lft)
            for row in frappe.get_all(
                "Item Group",
                filters={"name": ["in", group_names]},
                fields=["name", "lft"],
                limit_page_length=0,
            )
        }
        rows.sort(
            key=lambda row: (
                group_order.get(row.item_group, 2**31),
                (row.item_name or "").casefold(),
                (row.item_code or "").casefold(),
            )
        )
    return rows


def _uoms(item_codes: list[str]) -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = defaultdict(list)
    if not item_codes:
        return result
    rows = frappe.get_all(
        "UOM Conversion Detail",
        filters={"parent": ["in", item_codes], "parenttype": "Item"},
        fields=["parent", "uom", "conversion_factor"],
        order_by="idx asc",
        limit_page_length=0,
    )
    for row in rows:
        result[row.parent].append(
            {"uom": row.uom, "conversion_factor": flt(row.conversion_factor)}
        )
    return result


def _ensure_stock_uom(
    conversions: list[dict[str, Any]], stock_uom: str
) -> list[dict[str, Any]]:
    clean = [row for row in conversions if row.get("uom") and flt(row.get("conversion_factor")) > 0]
    if not any(row["uom"] == stock_uom for row in clean):
        clean.insert(0, {"uom": stock_uom, "conversion_factor": 1.0})
    return clean


def _packaging(stock_uom: str, conversions: list[dict[str, Any]]) -> str:
    alternatives = [row for row in conversions if row["uom"] != stock_uom]
    if not alternatives:
        return stock_uom
    labels = []
    for row in alternatives:
        factor = flt(row["conversion_factor"])
        factor_text = str(int(factor)) if factor.is_integer() else f"{factor:g}"
        labels.append(f"{factor_text} {stock_uom}/{row['uom']}")
    return " · ".join(labels)


def _stock(item_codes: list[str], warehouse: str) -> dict[str, float]:
    stock = {item_code: 0.0 for item_code in item_codes}
    if not item_codes:
        return stock
    rows = frappe.get_all(
        "Bin",
        filters={"item_code": ["in", item_codes], "warehouse": warehouse},
        fields=["item_code", "actual_qty", "reserved_qty", "reserved_stock"],
        limit_page_length=0,
    )
    for row in rows:
        stock[row.item_code] = available_quantity(
            row.actual_qty, row.reserved_qty, row.reserved_stock
        )
    return stock


def _public_images(items: list[dict[str, Any]]) -> dict[str, str | None]:
    urls = {row.image for row in items if row.image}
    file_privacy: dict[str, int] = {}
    if urls:
        for file_row in frappe.get_all(
            "File",
            filters={"file_url": ["in", list(urls)]},
            fields=["file_url", "is_private"],
            limit_page_length=0,
        ):
            file_privacy[file_row.file_url] = cint(file_row.is_private)

    result = {}
    for item in items:
        url = item.image or ""
        if url.startswith("/files/") and file_privacy.get(url) == 0:
            result[item.item_code] = url
        elif url.startswith("/assets/") and ".." not in url:
            result[item.item_code] = url
        else:
            result[item.item_code] = None
    return result


def _description(value: Any) -> str:
    return " ".join(strip_html(value or "").split())[:600]


def _public_item_dto(
    item: dict[str, Any],
    *, conversions: list[dict[str, Any]],
    quantity: float,
    image: str | None,
    item_group_name: str | None = None,
    item_group_name_fa: str | None = None,
    brand_name_fa: str | None = None,
    whole_number_uoms: set[str] | None = None,
) -> dict[str, Any]:
    uoms = _ensure_stock_uom(conversions, item.stock_uom)
    whole_number_uoms = whole_number_uoms or set()
    for row in uoms:
        row["whole_number"] = row["uom"] in whole_number_uoms
    dto = {
        "item_code": item.item_code,
        "item_name": item.item_name,
        "item_name_fa": getattr(item, PERSIAN_ITEM_FIELD, None) or None,
        "item_group": item.item_group,
        "item_group_name": item_group_name or item.item_group,
        "item_group_name_fa": item_group_name_fa or None,
        "brand": item.brand or None,
        "brand_name_fa": brand_name_fa or None,
        "image": image,
        "description": _description(item.description),
        "stock_uom": item.stock_uom,
        "uoms": uoms,
        "packaging": _packaging(item.stock_uom, uoms),
        "availability": "in_stock" if quantity > 0 else "out_of_stock",
    }
    assert tuple(dto) == PUBLIC_ITEM_FIELDS
    return dto


def _filter_by_packaging(
    candidates: list[dict[str, Any]], packaging: str | None
) -> list[dict[str, Any]]:
    packaging = str(packaging or "").strip()
    if not packaging:
        return candidates
    conversions = _uoms([row.item_code for row in candidates])
    return [
        row
        for row in candidates
        if any(
            conversion["uom"] == packaging and conversion["uom"] != row.stock_uom
            for conversion in conversions[row.item_code]
        )
    ]


def _build_category_tree(
    groups: list[dict[str, Any]], active_item_groups: list[str]
) -> list[dict[str, Any]]:
    """Build the complete configured Item Group tree with truthful item counts."""
    by_name = {row.name: row for row in groups}
    counts: dict[str, int] = defaultdict(int)
    for item_group in active_item_groups:
        current = by_name.get(item_group)
        seen = set()
        while current and current.name not in seen:
            seen.add(current.name)
            counts[current.name] += 1
            current = by_name.get(current.parent_item_group)

    children: dict[str | None, list[dict[str, Any]]] = defaultdict(list)
    for group in groups:
        if group.name == "All Item Groups":
            continue
        parent = (
            group.parent_item_group
            if group.parent_item_group in by_name
            and group.parent_item_group != "All Item Groups"
            else None
        )
        children[parent].append(
            {
                "name": group.name,
                "label_de": group.item_group_name or group.name,
                "label_fa": getattr(group, PERSIAN_ITEM_GROUP_FIELD, None) or None,
                "parent": parent,
                "count": counts[group.name],
                "is_group": cint(group.is_group),
                "children": [],
            }
        )

    def build(parent: str | None) -> list[dict[str, Any]]:
        nodes = children[parent]
        for node in nodes:
            node["children"] = build(node["name"])
        return nodes

    return build(None)


def _catalog_filters() -> dict[str, Any]:
    active = frappe.get_all(
        "Item",
        filters=_base_item_filters(),
        fields=["item_group", "brand", "item_code", "stock_uom"],
        order_by="item_code asc",
        limit_page_length=0,
    )
    groups = frappe.get_all(
        "Item Group",
        fields=[
            "name",
            "item_group_name",
            "parent_item_group",
            "is_group",
            "lft",
            "rgt",
            PERSIAN_ITEM_GROUP_FIELD,
        ],
        order_by="lft asc",
        limit_page_length=0,
    )
    active_brands = sorted({row.brand for row in active if row.brand}, key=str.casefold)
    brand_counts: dict[str, int] = defaultdict(int)
    for row in active:
        if row.brand:
            brand_counts[row.brand] += 1
    brand_rows = frappe.get_all(
        "Brand",
        filters={"name": ["in", active_brands]},
        fields=["name", PERSIAN_BRAND_FIELD],
        limit_page_length=0,
    ) if active_brands else []
    brand_fa = {row.name: row.get(PERSIAN_BRAND_FIELD) or None for row in brand_rows}
    conversions = _uoms([row.item_code for row in active])
    packaging_counts: dict[str, int] = defaultdict(int)
    for item in active:
        item_packaging_uoms = {
            row["uom"]
            for row in conversions[item.item_code]
            if row["uom"] != item.stock_uom
        }
        for uom in item_packaging_uoms:
            packaging_counts[uom] += 1
    item_codes = [row.item_code for row in active]
    stock = _stock(item_codes, get_public_warehouse())
    in_stock_count = sum(stock.get(item_code, 0) > 0 for item_code in item_codes)
    return {
        "item_groups": _build_category_tree(
            groups, [row.item_group for row in active if row.item_group]
        ),
        "brands": [
            {
                "name": name,
                "label_de": name,
                "label_fa": brand_fa.get(name),
                "count": brand_counts[name],
            }
            for name in active_brands
        ],
        "packaging": [
            {"uom": uom, "count": packaging_counts[uom]}
            for uom in sorted(packaging_counts, key=str.casefold)
        ],
        "availability": [
            {"value": "in_stock", "count": in_stock_count},
            {"value": "out_of_stock", "count": len(active) - in_stock_count},
        ],
        "total_count": len(active),
        "category_filter_rule": "all_item_groups_except_system_root",
    }


def get_catalog_page(
    *,
    search: str | None = None,
    item_group: str | None = None,
    brand: str | None = None,
    packaging: str | None = None,
    availability: str | None = None,
    sort: str | None = None,
    page: Any = 1,
    page_size: Any = DEFAULT_PAGE_SIZE,
    internal: bool = False,
) -> dict[str, Any]:
    search = unicodedata.normalize("NFC", (search or "").strip())[:120]
    page = _positive_int(page, 1)
    page_size = _positive_int(page_size, DEFAULT_PAGE_SIZE, MAX_PAGE_SIZE)
    warehouse = get_public_warehouse()
    candidates = _candidate_rows(
        search=search,
        item_group=item_group,
        brand=brand,
        sort=sort or "name_asc",
    )
    candidates = _filter_by_packaging(candidates, packaging)

    all_stock = None
    if availability in {"in_stock", "out_of_stock"}:
        all_stock = _stock([row.item_code for row in candidates], warehouse)
        want_stock = availability == "in_stock"
        candidates = [
            row for row in candidates if (all_stock.get(row.item_code, 0) > 0) == want_stock
        ]

    total = len(candidates)
    page_count = max(1, math.ceil(total / page_size))
    page = min(page, page_count)
    start = (page - 1) * page_size
    page_codes = [row.item_code for row in candidates[start : start + page_size]]

    fields = [
        "item_code",
        "item_name",
        PERSIAN_ITEM_FIELD,
        "item_group",
        "brand",
        "image",
        "description",
        "stock_uom",
    ]
    item_rows = frappe.get_all(
        "Item",
        filters={"item_code": ["in", page_codes]},
        fields=fields,
        limit_page_length=0,
    ) if page_codes else []
    by_code = {row.item_code: row for row in item_rows}
    item_rows = [by_code[code] for code in page_codes if code in by_code]
    conversions = _uoms(page_codes)
    all_uom_names = {
        row["uom"]
        for item_conversions in conversions.values()
        for row in item_conversions
        if row.get("uom")
    }
    all_uom_names.update(row.stock_uom for row in item_rows if row.stock_uom)
    whole_number_uoms = set(
        frappe.get_all(
            "UOM",
            filters={"name": ["in", sorted(all_uom_names)], "must_be_whole_number": 1},
            pluck="name",
            limit_page_length=0,
        )
    ) if all_uom_names else set()
    stock = all_stock or _stock(page_codes, warehouse)
    images = _public_images(item_rows)
    item_group_names = sorted({row.item_group for row in item_rows if row.item_group})
    group_names = {
        row.name: {
            "label_de": row.item_group_name or row.name,
            "label_fa": row.get(PERSIAN_ITEM_GROUP_FIELD) or None,
        }
        for row in frappe.get_all(
            "Item Group",
            filters={"name": ["in", item_group_names]},
            fields=["name", "item_group_name", PERSIAN_ITEM_GROUP_FIELD],
            limit_page_length=0,
        )
    } if item_group_names else {}
    brand_names = sorted({row.brand for row in item_rows if row.brand})
    brand_names_fa = {
        row.name: row.get(PERSIAN_BRAND_FIELD) or None
        for row in frappe.get_all(
            "Brand",
            filters={"name": ["in", brand_names]},
            fields=["name", PERSIAN_BRAND_FIELD],
            limit_page_length=0,
        )
    } if brand_names else {}

    items = []
    for item in item_rows:
        public = _public_item_dto(
            item,
            conversions=conversions[item.item_code],
            quantity=stock.get(item.item_code, 0),
            image=images[item.item_code],
            item_group_name=(group_names.get(item.item_group) or {}).get("label_de"),
            item_group_name_fa=(group_names.get(item.item_group) or {}).get("label_fa"),
            brand_name_fa=brand_names_fa.get(item.brand),
            whole_number_uoms=whole_number_uoms,
        )
        if internal:
            public.update(
                {
                    "available_stock": stock.get(item.item_code, 0),
                    "warehouses": [
                        {
                            "warehouse": warehouse,
                            "available": stock.get(item.item_code, 0),
                            "uom": item.stock_uom,
                        }
                    ],
                }
            )
        items.append(public)

    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "page_count": page_count,
        "filters": _catalog_filters(),
    }


def assert_public_payload_safe(payload: dict[str, Any]) -> None:
    banned = {
        "actual_qty",
        "stock_qty",
        "available_qty",
        "reserved_qty",
        "reserved_stock",
        "projected_qty",
        "warehouse",
        "warehouses",
        "valuation_rate",
        "purchase_rate",
        "available_stock",
        "rate",
        "price",
        "price_list_rate",
        "amount",
        "currency",
        "selling_price_list",
    }

    def visit(value: Any):
        if isinstance(value, dict):
            for key, child in value.items():
                if key.casefold() in banned:
                    raise AssertionError(f"Public catalog contains forbidden key: {key}")
                visit(child)
        elif isinstance(value, list):
            for child in value:
                visit(child)

    visit(payload)
