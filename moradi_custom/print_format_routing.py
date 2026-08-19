from __future__ import annotations

import frappe


INVOICE_PRINT_FORMAT = "MF Sales Invoice Landscape"
INVOICE_DOCTYPE = "Sales Invoice"
PRINT_DESIGNER_PDF_GENERATOR = "print_designer"


def ensure_invoice_pdf_generator() -> bool:
    """Route direct and background invoice PDFs through the same isolated generator.

    The Print Designer download endpoint supplies ``print_designer`` explicitly,
    while background calls such as ``frappe.attach_print`` use the value saved on
    the Print Format. Keeping that value in sync prevents Email Queue workers from
    falling back to wkhtmltopdf (or colliding with Frappe's own ``chrome`` hook).

    Returns True only when the database value was changed.
    """
    if not frappe.db.exists("Print Format", INVOICE_PRINT_FORMAT):
        return False

    values = frappe.db.get_value(
        "Print Format",
        INVOICE_PRINT_FORMAT,
        ["doc_type", "print_designer", "pdf_generator"],
        as_dict=True,
    )
    if not values or values.doc_type != INVOICE_DOCTYPE or not values.print_designer:
        frappe.logger("moradi_custom.print_format_routing").warning(
            "%s is not an enabled %s Print Designer format; PDF routing was not changed",
            INVOICE_PRINT_FORMAT,
            INVOICE_DOCTYPE,
        )
        return False

    if values.pdf_generator == PRINT_DESIGNER_PDF_GENERATOR:
        return False

    frappe.db.set_value(
        "Print Format",
        INVOICE_PRINT_FORMAT,
        "pdf_generator",
        PRINT_DESIGNER_PDF_GENERATOR,
        update_modified=False,
    )
    frappe.clear_cache(doctype="Print Format")
    return True
