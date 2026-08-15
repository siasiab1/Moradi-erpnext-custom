from __future__ import annotations

import frappe

from moradi_custom.payment_qr.sync import safe_sync_sales_invoice


def _refresh_sales_invoices(names: set[str]) -> None:
    for name in sorted(names):
        if name and frappe.db.exists("Sales Invoice", name):
            safe_sync_sales_invoice(frappe.get_doc("Sales Invoice", name), reload=True)


def sales_invoice_changed(doc, method: str | None = None) -> None:
    safe_sync_sales_invoice(doc, reload=method in {"on_submit", "on_update_after_submit", "on_cancel"})


def payment_entry_changed(doc, method: str | None = None) -> None:
    names = {
        row.reference_name
        for row in doc.get("references", [])
        if row.reference_doctype == "Sales Invoice" and row.reference_name
    }
    _refresh_sales_invoices(names)


def journal_entry_changed(doc, method: str | None = None) -> None:
    names = {
        row.reference_name
        for row in doc.get("accounts", [])
        if row.reference_type == "Sales Invoice" and row.reference_name
    }
    _refresh_sales_invoices(names)


def unreconcile_payment_changed(doc, method: str | None = None) -> None:
    names = {
        row.reference_name
        for row in doc.get("allocations", [])
        if row.reference_doctype == "Sales Invoice" and row.reference_name
    }
    _refresh_sales_invoices(names)

