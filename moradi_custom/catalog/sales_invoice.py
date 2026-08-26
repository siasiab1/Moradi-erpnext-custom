from __future__ import annotations

import hashlib
import json
import math
import re
from collections import defaultdict
from typing import Any

import frappe
from frappe import _
from frappe.utils import flt, nowdate

from moradi_custom.catalog.config import MAX_CART_LINES, get_invoice_warehouse
from moradi_custom.catalog.permissions import require_customer_read, require_salesperson

IDEMPOTENCY_TOKEN = re.compile(r"^[A-Za-z0-9_-]{16,100}$")
IDEMPOTENCY_TTL_SECONDS = 180


def _as_items(value: Any) -> list[dict[str, Any]]:
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except (TypeError, ValueError):
            frappe.throw(_("Die Warenkorbdaten sind ungültig."), frappe.ValidationError)
    if not isinstance(value, list) or not value:
        frappe.throw(_("Der Warenkorb ist leer."), frappe.ValidationError)
    if len(value) > MAX_CART_LINES:
        frappe.throw(_("Der Warenkorb enthält zu viele Positionen."), frappe.ValidationError)
    if not all(isinstance(row, dict) for row in value):
        frappe.throw(_("Die Warenkorbdaten sind ungültig."), frappe.ValidationError)
    return value


def _quantity(value: Any) -> float:
    try:
        quantity = float(str(value))
    except (TypeError, ValueError):
        quantity = 0
    if not math.isfinite(quantity) or quantity <= 0:
        frappe.throw(_("Die Menge muss größer als null sein."), frappe.ValidationError)
    if quantity > 1_000_000:
        frappe.throw(_("Die eingegebene Menge ist zu groß."), frappe.ValidationError)
    return quantity


def _clean_selections(value: Any) -> list[dict[str, Any]]:
    requested = _as_items(value)
    clean = []
    for row in requested:
        item_code = str(row.get("item_code") or "").strip()
        uom = str(row.get("uom") or "").strip()
        if not item_code or not uom:
            frappe.throw(_("Artikel und Einheit müssen angegeben werden."), frappe.ValidationError)
        clean.append({"item_code": item_code, "qty": _quantity(row.get("qty")), "uom": uom})

    combined: dict[tuple[str, str], float] = defaultdict(float)
    for row in clean:
        combined[(row["item_code"], row["uom"])] += row["qty"]
    return [
        {"item_code": item_code, "uom": uom, "qty": qty}
        for (item_code, uom), qty in combined.items()
    ]


def _company() -> str:
    company = frappe.defaults.get_user_default("Company") or frappe.db.get_single_value(
        "Global Defaults", "default_company"
    )
    if not company or not frappe.db.exists("Company", {"name": company, "is_group": 0}):
        frappe.throw(_("Es ist kein gültiges Standardunternehmen konfiguriert."), frappe.ValidationError)
    return company


def _validate_items(
    selections: list[dict[str, Any]], *, check_read_permission: bool = True
) -> None:
    item_codes = sorted({row["item_code"] for row in selections})
    items = frappe.get_all(
        "Item",
        filters={"item_code": ["in", item_codes]},
        fields=["item_code", "disabled", "is_sales_item", "has_variants", "stock_uom"],
        limit_page_length=0,
    )
    by_code = {row.item_code: row for row in items}
    if set(by_code) != set(item_codes):
        frappe.throw(_("Mindestens ein Artikel existiert nicht."), frappe.ValidationError)

    conversions: dict[str, dict[str, float]] = defaultdict(dict)
    for row in frappe.get_all(
        "UOM Conversion Detail",
        filters={"parent": ["in", item_codes], "parenttype": "Item"},
        fields=["parent", "uom", "conversion_factor"],
        limit_page_length=0,
    ):
        conversions[row.parent][row.uom] = flt(row.conversion_factor)

    for item_code, item in by_code.items():
        if check_read_permission:
            frappe.get_doc("Item", item_code).check_permission("read")
        if item.disabled or not item.is_sales_item or item.has_variants:
            frappe.throw(
                _("Artikel {0} ist nicht als aktiver Verkaufsartikel verfügbar.").format(item_code),
                frappe.ValidationError,
            )
        conversions[item_code].setdefault(item.stock_uom, 1.0)

    for row in selections:
        factor = conversions[row["item_code"]].get(row["uom"])
        if not factor or factor <= 0:
            frappe.throw(
                _("Die Einheit {0} ist für Artikel {1} nicht gültig.").format(
                    row["uom"], row["item_code"]
                ),
                frappe.ValidationError,
            )

    selected_uoms = sorted({row["uom"] for row in selections})
    whole_number_uoms = set(
        frappe.get_all(
            "UOM",
            filters={"name": ["in", selected_uoms], "must_be_whole_number": 1},
            pluck="name",
            limit_page_length=0,
        )
    )
    for row in selections:
        if row["uom"] in whole_number_uoms and not float(row["qty"]).is_integer():
            frappe.throw(
                _("Die Einheit {0} erlaubt nur ganze Mengen.").format(row["uom"]),
                frappe.ValidationError,
            )


def build_sales_invoice(customer: str, items: Any):
    require_salesperson()
    customer_doc = require_customer_read(customer)
    selections = _clean_selections(items)
    _validate_items(selections)

    company = _company()
    warehouse = get_invoice_warehouse(company=company)
    frappe.get_doc("Warehouse", warehouse).check_permission("read")

    invoice = frappe.new_doc("Sales Invoice")
    invoice.company = company
    invoice.customer = customer_doc.name
    invoice.posting_date = nowdate()
    invoice.set_warehouse = warehouse
    for selection in selections:
        invoice.append(
            "items",
            {
                "item_code": selection["item_code"],
                "qty": selection["qty"],
                "uom": selection["uom"],
                "warehouse": warehouse,
            },
        )

    # These are the same ERPNext controller methods used by the standard form.
    # No client price, conversion, tax, company, currency, or warehouse is copied.
    invoice.run_method("set_missing_values")
    invoice.run_method("set_taxes")
    invoice.run_method("set_taxes_and_charges")
    invoice.run_method("calculate_taxes_and_totals")

    missing_price = [
        row.item_code
        for row in invoice.items
        if not row.get("is_free_item") and flt(row.rate) <= 0 and flt(row.price_list_rate) <= 0
    ]
    if missing_price:
        frappe.throw(
            _("Für einen oder mehrere Artikel ist kein gültiger Verkaufspreis hinterlegt."),
            frappe.ValidationError,
        )
    return invoice


def price_selections(customer: str, items: Any) -> dict[str, Any]:
    invoice = build_sales_invoice(customer, items)
    return {
        "customer": invoice.customer,
        "currency": invoice.currency,
        "price_list": invoice.selling_price_list,
        "items": [
            {
                "item_code": row.item_code,
                "item_name": row.item_name,
                "uom": row.uom,
                "qty": flt(row.qty),
                "conversion_factor": flt(row.conversion_factor),
                "rate": flt(row.rate),
                "price_list_rate": flt(row.price_list_rate),
                "amount": flt(row.amount),
            }
            for row in invoice.items
        ],
        "subtotal": flt(invoice.net_total),
    }


def _payload_digest(customer: str, selections: list[dict[str, Any]]) -> str:
    serialized = json.dumps(
        {"customer": customer, "items": selections}, sort_keys=True, separators=(",", ":")
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def create_draft(customer: str, items: Any, idempotency_token: str) -> dict[str, str]:
    user = require_salesperson()
    token = str(idempotency_token or "").strip()
    if not IDEMPOTENCY_TOKEN.fullmatch(token):
        frappe.throw(_("Die Anforderungskennung ist ungültig."), frappe.ValidationError)

    selections = _clean_selections(items)
    digest = _payload_digest(customer, selections)
    token_hash = hashlib.sha256(f"{user}:{token}".encode()).hexdigest()
    lock_key = f"moradi_catalog_invoice_lock:{token_hash}"
    cache_key = f"moradi_catalog_invoice_result:{token_hash}"

    with frappe.cache.lock(lock_key, timeout=45, blocking_timeout=10):
        cached = frappe.cache.get_value(cache_key)
        if cached:
            cached = json.loads(cached) if isinstance(cached, str) else cached
            if cached.get("digest") != digest:
                frappe.throw(_("Diese Anforderungskennung wurde bereits verwendet."), frappe.ValidationError)
            return {"name": cached["name"], "route": cached["route"]}

        invoice = build_sales_invoice(customer, selections)
        invoice.insert()
        if invoice.docstatus != 0:
            frappe.throw(_("Der Rechnungsentwurf konnte nicht sicher erstellt werden."))

        result = {
            "name": invoice.name,
            "route": f"/app/sales-invoice/{invoice.name}",
        }
        frappe.cache.set_value(
            cache_key,
            json.dumps({**result, "digest": digest}),
            expires_in_sec=IDEMPOTENCY_TTL_SECONDS,
        )
        return result
