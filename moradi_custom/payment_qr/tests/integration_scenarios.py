from __future__ import annotations

import hashlib
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import frappe
from frappe.utils import add_days, nowdate

from moradi_custom.payment_qr.epc import format_amount
from moradi_custom.payment_qr.sync import MANAGED_FILE_PREFIX, sync_sales_invoice

VALIDATION_MARKER = "EPC QR automated validation - safe to delete"
PRINT_FORMAT = "MF Sales Invoice Landscape"


def _find_source_invoice():
    candidates = frappe.get_all(
        "Sales Invoice",
        filters={
            "docstatus": ["<", 2],
            "currency": "EUR",
            "is_return": 0,
            "is_pos": 0,
            "update_stock": 0,
        },
        fields=["name"],
        order_by="posting_date desc, creation desc",
        limit=20,
    )
    if not candidates:
        raise AssertionError("No suitable EUR Sales Invoice is available as a read-only test source")
    return frappe.get_doc("Sales Invoice", candidates[0].name)


def _make_draft_copy():
    invoice = frappe.copy_doc(_find_source_invoice())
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
    return invoice


def _managed_files(invoice_name: str):
    return frappe.get_all(
        "File",
        filters={
            "attached_to_doctype": "Sales Invoice",
            "attached_to_name": invoice_name,
            "file_name": ["like", f"{MANAGED_FILE_PREFIX}%"],
        },
        pluck="name",
    )


def _remove_managed_files(invoice_name: str) -> None:
    for name in _managed_files(invoice_name):
        frappe.get_doc("File", name).delete(ignore_permissions=True)


def _assert_payload(invoice, expected_amount: object) -> None:
    lines = invoice.custom_epc_payment_payload.split("\n")
    assert lines[0:4] == ["BCD", "002", "1", "SCT"]
    assert lines[7] == f"EUR{format_amount(expected_amount)}"
    assert lines[8:11] == ["", "", f"Rechnung {invoice.name}"]
    assert not invoice.custom_epc_payment_payload.endswith("\n")


def run_accounting_scenarios() -> dict:
    """Exercise first save, submit, partial payment, cancel, and full payment, then roll back."""
    savepoint = "epc_qr_accounting_validation"
    frappe.db.savepoint(savepoint)
    invoice_name = None
    try:
        invoice = _make_draft_copy()
        invoice_name = invoice.name
        assert invoice.custom_epc_payment_qr
        assert invoice.custom_epc_payment_signature
        draft_amount = invoice.outstanding_amount or invoice.rounded_total or invoice.grand_total
        _assert_payload(invoice, draft_amount)

        draft_signature = invoice.custom_epc_payment_signature
        draft_file_count = len(_managed_files(invoice.name))
        assert draft_file_count == 1
        assert sync_sales_invoice(invoice) is False
        assert len(_managed_files(invoice.name)) == draft_file_count

        invoice.submit()
        invoice.reload()
        original_outstanding = Decimal(str(invoice.outstanding_amount))
        assert original_outstanding > 0
        _assert_payload(invoice, original_outstanding)
        submitted_signature = invoice.custom_epc_payment_signature

        bank_ledger = frappe.db.get_value(
            "Bank Account",
            {
                "company": invoice.company,
                "is_company_account": 1,
                "is_default": 1,
                "disabled": 0,
            },
            "account",
        )
        assert bank_ledger
        from erpnext.accounts.doctype.payment_entry.payment_entry import get_payment_entry

        partial = (original_outstanding / Decimal("2")).quantize(Decimal("0.01"), ROUND_HALF_UP)
        payment = get_payment_entry("Sales Invoice", invoice.name, bank_account=bank_ledger)
        payment.reference_no = "EPC-QR-VALIDATION-PARTIAL"
        payment.reference_date = nowdate()
        payment.paid_amount = float(partial)
        payment.received_amount = float(partial)
        payment.references[0].allocated_amount = float(partial)
        payment.submit()

        invoice.reload()
        partial_outstanding = Decimal(str(invoice.outstanding_amount))
        assert partial_outstanding == original_outstanding - partial
        assert invoice.custom_epc_payment_signature != submitted_signature
        _assert_payload(invoice, partial_outstanding)
        partial_signature = invoice.custom_epc_payment_signature

        payment.cancel()
        invoice.reload()
        assert Decimal(str(invoice.outstanding_amount)) == original_outstanding
        assert invoice.custom_epc_payment_signature != partial_signature
        _assert_payload(invoice, original_outstanding)

        full_payment = get_payment_entry("Sales Invoice", invoice.name, bank_account=bank_ledger)
        full_payment.reference_no = "EPC-QR-VALIDATION-FULL"
        full_payment.reference_date = nowdate()
        full_payment.submit()
        invoice.reload()
        assert Decimal(str(invoice.outstanding_amount)) == 0
        assert not invoice.custom_epc_payment_qr
        assert not invoice.custom_epc_payment_payload
        assert not invoice.custom_epc_payment_signature
        assert not _managed_files(invoice.name)

        result = {
            "invoice": invoice.name,
            "draft_first_save": "PASS",
            "submitted_unpaid": "PASS",
            "partial_payment": "PASS",
            "payment_cancellation": "PASS",
            "fully_paid_hidden": "PASS",
            "original_amount": format_amount(original_outstanding),
            "partial_outstanding": format_amount(partial_outstanding),
            "draft_signature_changed_on_submit": draft_signature != submitted_signature,
        }
        return result
    finally:
        if invoice_name:
            _remove_managed_files(invoice_name)
        frappe.db.rollback(save_point=savepoint)


def create_pdf_validation_invoice() -> dict:
    invoice = _make_draft_copy()
    frappe.db.commit()
    return {
        "invoice": invoice.name,
        "qr_url": invoice.custom_epc_payment_qr,
        "signature": invoice.custom_epc_payment_signature,
    }


def generate_validation_pdf(invoice_name: str) -> dict:
    invoice = frappe.get_doc("Sales Invoice", invoice_name)
    if invoice.docstatus != 0 or invoice.remarks != VALIDATION_MARKER:
        raise AssertionError("Refusing to generate validation PDF for a non-validation Draft")
    pdf = frappe.get_print(
        "Sales Invoice",
        invoice.name,
        PRINT_FORMAT,
        doc=invoice,
        as_pdf=True,
        no_letterhead=1,
        pdf_generator="print_designer",
    )
    output = Path(frappe.get_site_path("private", "files", f"epc-qr-validation-{invoice.name}.pdf"))
    output.write_bytes(pdf)
    return {"path": str(output), "size": len(pdf), "sha256": hashlib.sha256(pdf).hexdigest()}


def cleanup_pdf_validation_invoice(invoice_name: str) -> dict:
    invoice = frappe.get_doc("Sales Invoice", invoice_name)
    if invoice.docstatus != 0 or invoice.remarks != VALIDATION_MARKER:
        raise AssertionError("Refusing to delete a non-validation Draft")
    _remove_managed_files(invoice.name)
    frappe.delete_doc("Sales Invoice", invoice.name, ignore_permissions=True, force=True)
    frappe.db.commit()
    return {"invoice": invoice_name, "deleted": not frappe.db.exists("Sales Invoice", invoice_name)}
