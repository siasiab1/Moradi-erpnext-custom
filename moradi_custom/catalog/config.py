from __future__ import annotations

import frappe
from frappe import _

DEFAULT_PUBLIC_WAREHOUSE = "Official Warehouse - MF"
DEFAULT_INVOICE_WAREHOUSE = "Official Warehouse - MF"
DEFAULT_PAGE_SIZE = 24
MAX_PAGE_SIZE = 48
MAX_CART_LINES = 100


def _configured_value(key: str, default: str) -> str:
    value = getattr(frappe.conf, key, None)
    return str(value or default).strip()


def get_public_warehouse(*, company: str | None = None) -> str:
    return validate_warehouse(
        _configured_value("moradi_catalog_public_warehouse", DEFAULT_PUBLIC_WAREHOUSE),
        company=company,
    )


def get_invoice_warehouse(*, company: str | None = None) -> str:
    return validate_warehouse(
        _configured_value("moradi_catalog_invoice_warehouse", DEFAULT_INVOICE_WAREHOUSE),
        company=company,
    )


def validate_warehouse(warehouse: str, *, company: str | None = None) -> str:
    values = frappe.db.get_value(
        "Warehouse",
        warehouse,
        ["name", "company", "is_group", "disabled"],
        as_dict=True,
    )
    if not values or values.is_group or values.disabled:
        frappe.throw(
            _("Das konfigurierte Verkaufslager ist nicht verfügbar."),
            frappe.ValidationError,
        )
    if company and values.company != company:
        frappe.throw(
            _("Das konfigurierte Verkaufslager gehört nicht zum ausgewählten Unternehmen."),
            frappe.ValidationError,
        )
    return values.name

