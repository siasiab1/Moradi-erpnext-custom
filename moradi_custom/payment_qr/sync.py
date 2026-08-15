from __future__ import annotations

import hashlib
import json
from typing import TYPE_CHECKING

import frappe
from frappe.utils.file_manager import save_file

from moradi_custom.payment_qr.eligibility import select_payable_amount
from moradi_custom.payment_qr.epc import EPCPayment, EPCValidationError, build_epc_payload
from moradi_custom.payment_qr.qr_image import generate_qr_png
from moradi_custom.payment_qr.resolver import resolve_beneficiary_bank_account

if TYPE_CHECKING:
    from frappe.model.document import Document

QR_FIELD = "custom_epc_payment_qr"
PAYLOAD_FIELD = "custom_epc_payment_payload"
SIGNATURE_FIELD = "custom_epc_payment_signature"
MANAGED_FILE_PREFIX = "epc-payment-qr-"


def _managed_file_name(invoice_name: str, signature: str) -> str:
    del invoice_name
    return f"{MANAGED_FILE_PREFIX}{signature}.png"


def _signature(invoice: "Document", beneficiary: object, amount: object, payload: str) -> str:
    values = {
        "company": invoice.company,
        "beneficiary_name": beneficiary.beneficiary_name,
        "iban": beneficiary.iban,
        "bic": beneficiary.bic,
        "currency": "EUR",
        "amount": str(amount),
        "invoice": invoice.name,
        "payload": payload,
    }
    serialized = json.dumps(values, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def _get_attached_file(file_url: str | None, invoice_name: str):
    if not file_url:
        return None
    name = frappe.db.get_value(
        "File",
        {
            "file_url": file_url,
            "attached_to_doctype": "Sales Invoice",
            "attached_to_name": invoice_name,
            "attached_to_field": QR_FIELD,
        },
        "name",
    )
    return frappe.get_doc("File", name) if name else None


def _remove_managed_file(file_url: str | None, invoice_name: str) -> None:
    file_doc = _get_attached_file(file_url, invoice_name)
    if file_doc and file_doc.file_name.startswith(MANAGED_FILE_PREFIX):
        file_doc.delete(ignore_permissions=True)


def clear_payment_qr(invoice: "Document") -> None:
    old_url = invoice.get(QR_FIELD)
    if old_url or invoice.get(PAYLOAD_FIELD) or invoice.get(SIGNATURE_FIELD):
        frappe.db.set_value(
            "Sales Invoice",
            invoice.name,
            {QR_FIELD: None, PAYLOAD_FIELD: None, SIGNATURE_FIELD: None},
            update_modified=False,
        )
        invoice.set(QR_FIELD, None)
        invoice.set(PAYLOAD_FIELD, None)
        invoice.set(SIGNATURE_FIELD, None)
    _remove_managed_file(old_url, invoice.name)


def sync_sales_invoice(invoice: "Document", *, reload: bool = False) -> bool:
    if reload:
        invoice = frappe.get_doc("Sales Invoice", invoice.name)
    if invoice.is_new() or not invoice.name:
        return False

    amount = select_payable_amount(
        currency=invoice.currency,
        docstatus=invoice.docstatus,
        outstanding_amount=invoice.outstanding_amount,
        rounded_total=invoice.rounded_total,
        grand_total=invoice.grand_total,
    )
    if amount is None:
        clear_payment_qr(invoice)
        return False

    beneficiary = resolve_beneficiary_bank_account(invoice.company)
    payload = build_epc_payload(
        EPCPayment(
            beneficiary_name=beneficiary.beneficiary_name,
            iban=beneficiary.iban,
            bic=beneficiary.bic,
            amount=amount,
            currency=invoice.currency,
            remittance=f"Rechnung {invoice.name}",
        )
    )
    signature = _signature(invoice, beneficiary, amount, payload)
    old_url = invoice.get(QR_FIELD)
    attached_file = _get_attached_file(old_url, invoice.name)
    if (
        invoice.get(SIGNATURE_FIELD) == signature
        and attached_file
        and not attached_file.is_private
    ):
        return False

    png = generate_qr_png(payload)
    file_doc = save_file(
        _managed_file_name(invoice.name, signature),
        png,
        "Sales Invoice",
        invoice.name,
        # Print Designer's headless PDF renderer fetches image URLs without the
        # Desk session cookie. A private File therefore renders as an empty box.
        # The full SHA-256 filename makes this public print asset unguessable.
        is_private=0,
        df=QR_FIELD,
    )
    frappe.db.set_value(
        "Sales Invoice",
        invoice.name,
        {QR_FIELD: file_doc.file_url, PAYLOAD_FIELD: payload, SIGNATURE_FIELD: signature},
        update_modified=False,
    )
    invoice.set(QR_FIELD, file_doc.file_url)
    invoice.set(PAYLOAD_FIELD, payload)
    invoice.set(SIGNATURE_FIELD, signature)
    if old_url and old_url != file_doc.file_url:
        _remove_managed_file(old_url, invoice.name)
    return True


def safe_sync_sales_invoice(invoice: "Document", *, reload: bool = False) -> bool:
    try:
        return sync_sales_invoice(invoice, reload=reload)
    except EPCValidationError as exc:
        try:
            current = frappe.get_doc("Sales Invoice", invoice.name) if reload else invoice
            clear_payment_qr(current)
        except Exception:
            frappe.logger("moradi_custom.payment_qr").exception(
                "Unable to clear invalid EPC payment QR for Sales Invoice %s", invoice.name
            )
        frappe.logger("moradi_custom.payment_qr").warning(
            "EPC payment QR skipped for Sales Invoice %s: %s", invoice.name, exc
        )
    except Exception:
        try:
            current = frappe.get_doc("Sales Invoice", invoice.name) if reload else invoice
            clear_payment_qr(current)
        except Exception:
            frappe.logger("moradi_custom.payment_qr").exception(
                "Unable to clear failed EPC payment QR for Sales Invoice %s", invoice.name
            )
        frappe.logger("moradi_custom.payment_qr").exception(
            "EPC payment QR generation failed for Sales Invoice %s", invoice.name
        )
    return False
