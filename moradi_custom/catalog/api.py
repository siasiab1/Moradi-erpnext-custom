from __future__ import annotations

import frappe
from frappe import _

from moradi_custom.catalog.data import assert_public_payload_safe, get_catalog_page
from moradi_custom.catalog.permissions import (
    require_customer_search_access,
    require_salesperson,
)
from moradi_custom.catalog.sales_invoice import create_draft, price_selections
from moradi_custom.catalog.sales_order import create_draft as create_order_draft


@frappe.whitelist(allow_guest=True)
def get_public_catalog(**kwargs):
    payload = get_catalog_page(
        search=kwargs.get("search"),
        item_group=kwargs.get("item_group"),
        brand=kwargs.get("brand"),
        packaging=kwargs.get("packaging"),
        availability=kwargs.get("availability"),
        sort=kwargs.get("sort"),
        page=kwargs.get("page"),
        page_size=kwargs.get("page_size"),
        internal=False,
    )
    assert_public_payload_safe(payload)
    return payload


@frappe.whitelist()
def get_sales_catalog(**kwargs):
    require_salesperson()
    return get_catalog_page(
        search=kwargs.get("search"),
        item_group=kwargs.get("item_group"),
        brand=kwargs.get("brand"),
        packaging=kwargs.get("packaging"),
        availability=kwargs.get("availability"),
        sort=kwargs.get("sort"),
        page=kwargs.get("page"),
        page_size=kwargs.get("page_size"),
        internal=True,
    )


@frappe.whitelist()
def search_customers(search: str = "", start: int = 0, page_length: int = 12):
    require_customer_search_access()
    number_field = frappe.get_meta("Customer").get_field("custom_customer_number")
    if not number_field or number_field.fieldtype not in {"Data", "Int"}:
        frappe.throw(
            _("Das konfigurierte Feld für die Kundennummer ist nicht verfügbar."),
            frappe.ValidationError,
        )
    search = (search or "").strip()[:120]
    page_length = min(max(int(page_length or 12), 1), 20)
    start = max(int(start or 0), 0)
    escaped = search.replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{escaped}%"
    rows = frappe.get_list(
        "Customer",
        filters={"disabled": 0},
        or_filters={
            "name": ["like", pattern],
            "customer_name": ["like", pattern],
            number_field.fieldname: ["like", pattern],
        },
        fields=["name", "customer_name", number_field.fieldname],
        order_by="customer_name asc",
        start=start,
        page_length=page_length,
    )
    return [
        {
            "name": row.name,
            "customer_name": row.customer_name,
            "customer_number": row.get(number_field.fieldname) or None,
        }
        for row in rows
    ]


@frappe.whitelist()
def get_sales_prices(customer: str, items):
    return price_selections(customer, items)


@frappe.whitelist(methods=["POST"])
def create_draft_sales_invoice(customer: str, items, idempotency_token: str):
    return create_draft(customer, items, idempotency_token)


@frappe.whitelist(methods=["POST"])
def create_draft_sales_order(items, idempotency_token: str):
    return create_order_draft(items, idempotency_token)
