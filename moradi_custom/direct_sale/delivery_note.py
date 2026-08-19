from __future__ import annotations

from typing import TYPE_CHECKING

import frappe
from frappe import _

if TYPE_CHECKING:
    from frappe.model.document import Document

OFFICIAL = "Official"
DIRECT_SALE = "Direct Sale"
VALID_BILLING_MODES = frozenset({OFFICIAL, DIRECT_SALE})
BILLING_MODE_REQUIRED_ERROR = "Billing Mode is required."
INVALID_BILLING_MODE_ERROR = "Billing Mode must be Official or Direct Sale."
MIXED_BILLING_MODE_ERROR = (
    "Official and Direct Sale orders cannot be combined in the same Delivery Note."
)


def _referenced_sales_orders(delivery_note: "Document") -> list[str]:
    return sorted(
        {
            sales_order
            for row in delivery_note.get("items", [])
            if (sales_order := row.get("against_sales_order"))
        }
    )


def _normalized_billing_mode(value: str | None) -> str:
    return value or OFFICIAL


def sync_billing_mode(doc: "Document", method: str | None = None) -> None:
    del method

    sales_order_names = _referenced_sales_orders(doc)
    if not sales_order_names:
        billing_mode = doc.get("custom_billing_mode")
        if not billing_mode:
            frappe.throw(_(BILLING_MODE_REQUIRED_ERROR))
        if billing_mode not in VALID_BILLING_MODES:
            frappe.throw(_(INVALID_BILLING_MODE_ERROR))
        return

    sales_orders = frappe.get_all(
        "Sales Order",
        filters={"name": ["in", sales_order_names]},
        fields=["name", "custom_billing_mode"],
        limit_page_length=0,
    )
    billing_mode_by_name = {
        sales_order.get("name"): sales_order.get("custom_billing_mode")
        for sales_order in sales_orders
    }
    billing_modes = {
        _normalized_billing_mode(billing_mode_by_name.get(name))
        for name in sales_order_names
    }

    if len(billing_modes) > 1:
        frappe.throw(_(MIXED_BILLING_MODE_ERROR))

    doc.set("custom_billing_mode", billing_modes.pop())
