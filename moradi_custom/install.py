from __future__ import annotations

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


CUSTOM_FIELDS = {
    "Sales Invoice": [
        {
            "fieldname": "custom_epc_payment_qr",
            "label": "EPC Payment QR",
            "fieldtype": "Attach Image",
            "read_only": 1,
            "hidden": 1,
            "print_hide": 1,
            "no_copy": 1,
        },
        {
            "fieldname": "custom_epc_payment_payload",
            "label": "EPC Payment Payload",
            "fieldtype": "Long Text",
            "read_only": 1,
            "hidden": 1,
            "print_hide": 1,
            "no_copy": 1,
        },
        {
            "fieldname": "custom_epc_payment_signature",
            "label": "EPC Payment Signature",
            "fieldtype": "Data",
            "length": 64,
            "read_only": 1,
            "hidden": 1,
            "print_hide": 1,
            "no_copy": 1,
        },
    ]
}


def ensure_custom_fields() -> None:
    create_custom_fields(CUSTOM_FIELDS, update=True)
    frappe.clear_cache(doctype="Sales Invoice")


def after_install() -> None:
    ensure_custom_fields()
    from moradi_custom.dunning_print_format import ensure_dunning_print_format
    from moradi_custom.invoice_precision_layout import ensure_invoice_precision_layout
    from moradi_custom.invoice_page_visibility import ensure_invoice_page_visibility
    from moradi_custom.payment_qr.template import ensure_print_designer_template
    from moradi_custom.print_format_routing import ensure_invoice_pdf_generator

    ensure_print_designer_template()
    ensure_invoice_page_visibility()
    ensure_invoice_precision_layout()
    ensure_invoice_pdf_generator()
    ensure_dunning_print_format()


def after_migrate() -> None:
    ensure_custom_fields()
    from moradi_custom.dunning_print_format import ensure_dunning_print_format
    from moradi_custom.invoice_precision_layout import ensure_invoice_precision_layout
    from moradi_custom.invoice_page_visibility import ensure_invoice_page_visibility
    from moradi_custom.payment_qr.template import ensure_print_designer_template
    from moradi_custom.print_format_routing import ensure_invoice_pdf_generator

    ensure_print_designer_template()
    ensure_invoice_page_visibility()
    ensure_invoice_precision_layout()
    ensure_invoice_pdf_generator()
    ensure_dunning_print_format()

