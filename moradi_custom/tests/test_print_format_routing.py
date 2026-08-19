from __future__ import annotations

import unittest
from types import SimpleNamespace
from unittest.mock import patch

from moradi_custom.print_format_routing import (
    INVOICE_DOCTYPE,
    INVOICE_PRINT_FORMAT,
    PRINT_DESIGNER_PDF_GENERATOR,
    ensure_invoice_pdf_generator,
)


class TestPrintFormatRouting(unittest.TestCase):
    @patch("moradi_custom.print_format_routing.frappe")
    def test_routes_designer_format_to_isolated_generator(self, frappe):
        frappe.db.exists.return_value = True
        frappe.db.get_value.return_value = SimpleNamespace(
            doc_type=INVOICE_DOCTYPE,
            print_designer=1,
            pdf_generator="wkhtmltopdf",
        )

        self.assertTrue(ensure_invoice_pdf_generator())
        frappe.db.set_value.assert_called_once_with(
            "Print Format",
            INVOICE_PRINT_FORMAT,
            "pdf_generator",
            PRINT_DESIGNER_PDF_GENERATOR,
            update_modified=False,
        )
        frappe.clear_cache.assert_called_once_with(doctype="Print Format")

    @patch("moradi_custom.print_format_routing.frappe")
    def test_is_idempotent_when_already_configured(self, frappe):
        frappe.db.exists.return_value = True
        frappe.db.get_value.return_value = SimpleNamespace(
            doc_type=INVOICE_DOCTYPE,
            print_designer=1,
            pdf_generator=PRINT_DESIGNER_PDF_GENERATOR,
        )

        self.assertFalse(ensure_invoice_pdf_generator())
        frappe.db.set_value.assert_not_called()
        frappe.clear_cache.assert_not_called()

    @patch("moradi_custom.print_format_routing.frappe")
    def test_missing_format_is_unchanged(self, frappe):
        frappe.db.exists.return_value = False

        self.assertFalse(ensure_invoice_pdf_generator())
        frappe.db.get_value.assert_not_called()


if __name__ == "__main__":
    unittest.main()
