from __future__ import annotations

from typing import TYPE_CHECKING

import frappe
from frappe import _

from moradi_custom.direct_sale.delivery_note import DIRECT_SALE

if TYPE_CHECKING:
    from frappe.model.document import Document

DIRECT_SALE_INVOICE_ERROR = "Sales Invoice cannot be created from a Direct Sale transaction."


def _referenced_documents(sales_invoice: "Document", fieldname: str) -> list[str]:
    return sorted(
        {
            reference
            for row in sales_invoice.get("items", [])
            if (reference := row.get(fieldname))
        }
    )


def _contains_direct_sale(doctype: str, names: list[str]) -> bool:
    if not names:
        return False
    return bool(
        frappe.get_all(
            doctype,
            filters={
                "name": ["in", names],
                "custom_billing_mode": DIRECT_SALE,
            },
            pluck="name",
            limit_page_length=1,
        )
    )


def validate_direct_sale_invoice_block(doc: "Document", method: str | None = None) -> None:
    del method

    delivery_notes = _referenced_documents(doc, "delivery_note")
    sales_orders = _referenced_documents(doc, "sales_order")
    if _contains_direct_sale("Delivery Note", delivery_notes) or _contains_direct_sale(
        "Sales Order", sales_orders
    ):
        frappe.throw(_(DIRECT_SALE_INVOICE_ERROR))
