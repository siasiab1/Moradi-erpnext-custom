from __future__ import annotations

import unittest
import sys
from unittest.mock import MagicMock, patch

sys.modules.setdefault("frappe", MagicMock())

from moradi_custom.dunning_print_format import (
    CSS,
    HTML,
    PRINT_FORMAT_DOCTYPE,
    PRINT_FORMAT_NAME,
    PRINT_FORMAT_VALUES,
    ensure_dunning_print_format,
)


class TestDunningPrintFormat(unittest.TestCase):
    def test_single_format_has_real_dunning_bindings_and_dynamic_titles(self):
        self.assertEqual(PRINT_FORMAT_NAME, "MF Dunning Portrait")
        self.assertEqual(PRINT_FORMAT_DOCTYPE, "Dunning")
        self.assertIn('"Mahnung 1" in (doc.dunning_type or "")', HTML)
        self.assertIn('"Mahnung 2" in (doc.dunning_type or "")', HTML)
        self.assertIn('"Inkasso" in (doc.dunning_type or "")', HTML)
        self.assertIn("doc.overdue_payments", HTML)
        for fieldname in (
            "sales_invoice",
            "due_date",
            "overdue_days",
            "outstanding",
            "interest",
            "total_outstanding",
            "dunning_fee",
            "total_interest",
            "grand_total",
            "body_text",
            "closing_text",
        ):
            self.assertIn(fieldname, HTML)

    def test_a4_portrait_header_footer_and_safe_dynamic_company_data(self):
        self.assertIn("size: A4 portrait", CSS)
        self.assertIn('id="header-html"', HTML)
        self.assertIn('portrait_header("mf-managed-header")', HTML)
        self.assertIn('id="footer-html"', HTML)
        self.assertIn('portrait_footer("mf-managed-footer")', HTML)
        self.assertIn("margin-top: 36mm", CSS)
        self.assertIn("/files/MoradiFoodLogo.png", HTML)
        self.assertNotIn("Moradi_Header_MF_Sales_Invoice_Landscape", HTML)
        self.assertNotIn("Moradi_Footer_", HTML)
        self.assertIn('frappe.db.get_value(\n    "Company"', HTML)
        self.assertIn('frappe.db.get_value(\n    "Bank Account"', HTML)
        self.assertIn('"custom_customer_number"', HTML)
        self.assertEqual(PRINT_FORMAT_VALUES["pdf_generator"], "wkhtmltopdf")

    @patch("moradi_custom.dunning_print_format.frappe")
    def test_existing_format_is_reconciled(self, frappe):
        frappe.db.exists.return_value = True
        doc = MagicMock()
        values = dict(PRINT_FORMAT_VALUES)
        values["html"] = "old"
        doc.get.side_effect = values.get
        frappe.get_doc.return_value = doc

        self.assertTrue(ensure_dunning_print_format())
        doc.set.assert_any_call("html", HTML)
        doc.save.assert_called_once_with()
        frappe.clear_cache.assert_called_once_with(doctype="Print Format")

    @patch("moradi_custom.dunning_print_format.frappe")
    def test_existing_current_format_is_idempotent(self, frappe):
        frappe.db.exists.return_value = True
        doc = MagicMock()
        doc.get.side_effect = PRINT_FORMAT_VALUES.get
        frappe.get_doc.return_value = doc

        self.assertFalse(ensure_dunning_print_format())
        doc.save.assert_not_called()
        frappe.clear_cache.assert_not_called()


if __name__ == "__main__":
    unittest.main()
