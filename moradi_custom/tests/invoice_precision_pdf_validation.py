"""Disposable PDF fixtures for manual invoice precision-layout validation."""

from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import frappe
from frappe.utils import add_days, nowdate

from moradi_custom.payment_qr.tests.integration_scenarios import _remove_managed_files


PRINT_FORMAT = "MF Sales Invoice Landscape"
VALIDATION_MARKER = "Invoice precision layout validation - safe to delete"


def _source_invoice():
    name = frappe.db.get_value(
        "Sales Invoice",
        {"currency": "EUR", "is_return": 0},
        "name",
        order_by="creation desc",
    )
    if not name:
        raise AssertionError("No EUR Sales Invoice exists for a disposable PDF fixture")
    return frappe.get_doc("Sales Invoice", name)


def create_validation_invoice() -> dict:
    invoice = frappe.copy_doc(_source_invoice())
    invoice.name = None
    invoice.docstatus = 0
    invoice.status = "Draft"
    invoice.amended_from = None
    invoice.is_return = 0
    invoice.return_against = None
    invoice.is_pos = 0
    invoice.update_stock = 0
    invoice.set_posting_time = 1
    invoice.posting_date = nowdate()
    invoice.due_date = add_days(nowdate(), 30)
    invoice.payment_terms_template = None
    invoice.set("payment_schedule", [])
    invoice.remarks = VALIDATION_MARKER
    invoice.outstanding_amount = 0
    invoice.paid_amount = 0
    invoice.base_paid_amount = 0
    invoice.change_amount = 0
    invoice.base_change_amount = 0
    invoice.custom_epc_payment_qr = None
    invoice.custom_epc_payment_payload = None
    invoice.custom_epc_payment_signature = None
    for table in ("advances", "payments", "timesheets"):
        if invoice.meta.get_field(table):
            invoice.set(table, [])
    for item in invoice.get("items", []):
        for fieldname in ("sales_order", "so_detail", "delivery_note", "dn_detail"):
            if item.meta.get_field(fieldname):
                item.set(fieldname, None)
    invoice.insert(ignore_permissions=True)
    invoice.reload()
    frappe.db.commit()
    if not invoice.custom_epc_payment_qr:
        raise AssertionError("Disposable invoice did not receive its EPC QR")
    return {"invoice": invoice.name, "qr_url": invoice.custom_epc_payment_qr}


def _clone(invoice):
    return copy.deepcopy(invoice)


def _repeat_items(invoice, count: int) -> None:
    source = invoice.items[0].as_dict()
    transient_fields = (
        "name",
        "parent",
        "parentfield",
        "parenttype",
        "creation",
        "modified",
        "owner",
        "modified_by",
    )
    for fieldname in transient_fields:
        source.pop(fieldname, None)
    invoice.set("items", [])
    for index in range(count):
        row = dict(source)
        row["idx"] = index + 1
        invoice.append("items", row)


def _set_taxes(invoice, rates: list[tuple[float, float]]) -> None:
    invoice.set("taxes", [])
    for index, (rate, amount) in enumerate(rates, 1):
        rate_text = ("%.6f" % rate).rstrip("0").rstrip(".")
        invoice.append(
            "taxes",
            {
                "idx": index,
                "charge_type": "On Net Total",
                "description": f"Validation VAT {rate_text}%",
                "account_head": f"Validation VAT {rate_text}%",
                "rate": rate,
                "tax_amount": amount,
                "base_tax_amount": amount,
                "total": float(invoice.net_total or 0) + amount,
                "base_total": float(invoice.base_net_total or invoice.net_total or 0) + amount,
            },
        )
    tax_total = sum(amount for _, amount in rates)
    shipping = float(invoice.custom_shipping_cost or 0)
    invoice.total_taxes_and_charges = tax_total
    invoice.base_total_taxes_and_charges = tax_total
    invoice.grand_total = float(invoice.net_total or 0) + tax_total + shipping
    invoice.base_grand_total = float(invoice.base_net_total or invoice.net_total or 0) + tax_total + shipping
    invoice.rounded_total = invoice.grand_total
    invoice.base_rounded_total = invoice.base_grand_total


def _render(invoice, filename: str) -> dict:
    pdf = frappe.get_print(
        "Sales Invoice",
        invoice.name,
        PRINT_FORMAT,
        doc=invoice,
        as_pdf=True,
        no_letterhead=1,
        pdf_generator="print_designer",
    )
    output = Path(frappe.get_site_path("private", "files", filename))
    output.write_bytes(pdf)
    return {
        "path": str(output),
        "size": len(pdf),
        "sha256": hashlib.sha256(pdf).hexdigest(),
    }


def generate_validation_pdfs(invoice_name: str) -> dict:
    base = frappe.get_doc("Sales Invoice", invoice_name)
    if base.docstatus != 0 or base.remarks != VALIDATION_MARKER:
        raise AssertionError("Refusing to use a non-validation Sales Invoice")
    base.custom_shipping_cost = 0

    scenarios = {}
    basic = _clone(base)
    scenarios["one_page_basic"] = _render(basic, "invoice-precision-one-page-basic.pdf")

    continuation = _clone(base)
    _repeat_items(continuation, 18)
    scenarios["two_page_continuation"] = _render(
        continuation, "invoice-precision-two-page-continuation.pdf"
    )

    shipping = _clone(base)
    shipping.custom_shipping_cost = 25
    scenarios["shipping_positive"] = _render(
        shipping, "invoice-precision-shipping-positive.pdf"
    )

    multiple = _clone(base)
    _set_taxes(multiple, [(10, 2.88), (20, 5.76)])
    scenarios["multiple_taxes"] = _render(
        multiple, "invoice-precision-multiple-taxes.pdf"
    )

    arbitrary = _clone(base)
    _set_taxes(arbitrary, [(4.9, 1.41), (10, 2.88), (20, 5.76)])
    scenarios["arbitrary_taxes_4_9_10_20"] = _render(
        arbitrary, "invoice-precision-arbitrary-taxes-4_9-10-20.pdf"
    )

    zero = _clone(base)
    _set_taxes(zero, [(10, 0), (20, 0)])
    scenarios["zero_tax"] = _render(zero, "invoice-precision-zero-tax.pdf")
    return scenarios


def cleanup_validation_invoice(invoice_name: str) -> dict:
    invoice = frappe.get_doc("Sales Invoice", invoice_name)
    if invoice.docstatus != 0 or invoice.remarks != VALIDATION_MARKER:
        raise AssertionError("Refusing to delete a non-validation Sales Invoice")
    _remove_managed_files(invoice.name)
    frappe.delete_doc("Sales Invoice", invoice.name, ignore_permissions=True, force=True)
    frappe.db.commit()
    return {"invoice": invoice_name, "deleted": not frappe.db.exists("Sales Invoice", invoice_name)}
