from __future__ import annotations

import unittest
from pathlib import Path

try:
    import erpnext.controllers
    import frappe
    from erpnext.controllers.status_updater import status_map
except (ImportError, ModuleNotFoundError):
    erpnext = None
    frappe = None
    status_map = None


class AttributeDict(dict):
    def __getattr__(self, key):
        return self.get(key)


def get_standard_status(doctype, **values):
    document = AttributeDict(values)
    for status, condition in reversed(status_map[doctype]):
        if condition is None:
            return status
        if condition.startswith("eval:") and eval(
            condition[5:],
            {"__builtins__": {}},
            {"self": document},
        ):
            return status
    raise AssertionError(f"No standard status matched {doctype}: {values}")


@unittest.skipUnless(status_map, "ERPNext runtime is not installed")
class TestERPNextDirectSaleStatusSemantics(unittest.TestCase):
    @staticmethod
    def method_source(path, method_name):
        source = path.read_text(encoding="utf-8")
        return source.split(f"\n\tdef {method_name}(self", 1)[1].split("\n\tdef ", 1)[0]

    def sales_order_status(self, *, per_delivered, docstatus=1):
        return get_standard_status(
            "Sales Order",
            docstatus=docstatus,
            status="",
            per_billed=100,
            per_delivered=per_delivered,
            skip_delivery_note=0,
            advance_payment_status="",
        )

    def test_direct_sale_sales_order_not_delivered_is_to_deliver(self):
        self.assertEqual(self.sales_order_status(per_delivered=0), "To Deliver")

    def test_direct_sale_sales_order_partial_delivery_is_to_deliver(self):
        self.assertEqual(self.sales_order_status(per_delivered=42), "To Deliver")

    def test_direct_sale_sales_order_fully_delivered_is_completed(self):
        self.assertEqual(self.sales_order_status(per_delivered=100), "Completed")

    def test_delivery_note_cancellation_reopens_delivery_not_billing(self):
        self.assertEqual(self.sales_order_status(per_delivered=0), "To Deliver")

    def test_direct_sale_delivery_note_is_completed_at_one_hundred_percent(self):
        status = get_standard_status(
            "Delivery Note",
            docstatus=1,
            status="",
            per_billed=100,
            per_returned=0,
            is_return=0,
        )

        self.assertEqual(status, "Completed")

    def test_cancelled_delivery_note_uses_standard_cancelled_status(self):
        status = get_standard_status(
            "Delivery Note",
            docstatus=2,
            status="",
            per_billed=0,
            per_returned=0,
            is_return=0,
        )

        self.assertEqual(status, "Cancelled")

    def test_delivery_note_cancellation_recalculates_standard_billing_percentage(self):
        delivery_note_path = (
            Path(erpnext.__file__).parent
            / "stock"
            / "doctype"
            / "delivery_note"
            / "delivery_note.py"
        )
        on_cancel_source = self.method_source(delivery_note_path, "on_cancel")

        self.assertIn("self.update_billing_status()", on_cancel_source)

    def test_standard_delivery_note_cancel_reverses_stock_and_cogs(self):
        delivery_note_path = (
            Path(erpnext.__file__).parent
            / "stock"
            / "doctype"
            / "delivery_note"
            / "delivery_note.py"
        )
        on_cancel_source = self.method_source(delivery_note_path, "on_cancel")

        self.assertIn("self.update_prevdoc_status()", on_cancel_source)
        self.assertIn("self.update_stock_ledger()", on_cancel_source)
        self.assertIn("self.make_gl_entries_on_cancel()", on_cancel_source)

    def test_standard_journal_entry_cancel_reverses_gl_entries(self):
        journal_entry_path = (
            Path(erpnext.__file__).parent
            / "accounts"
            / "doctype"
            / "journal_entry"
            / "journal_entry.py"
        )
        on_cancel_source = self.method_source(journal_entry_path, "on_cancel")

        self.assertIn("self.make_gl_entries(1)", on_cancel_source)

    def test_frappe_cancel_honors_document_level_ignored_doctype_only(self):
        delete_doc_source = (
            Path(frappe.__file__).parent / "model" / "delete_doc.py"
        ).read_text(encoding="utf-8")
        get_linked_docs_source = delete_doc_source.split(
            "def get_linked_docs(doc, method=\"Delete\")", 1
        )[1].split("\n\ndef ", 1)[0]

        self.assertIn('method == "Cancel"', get_linked_docs_source)
        self.assertIn("doc.get(\"ignore_linked_doctypes\")", get_linked_docs_source)
        self.assertIn("ignored_doctypes.update(doc_ignore_flags)", get_linked_docs_source)
        self.assertIn("link_dt in ignored_doctypes", get_linked_docs_source)

    def test_frappe_cancel_sets_document_docstatus_cancelled(self):
        document_source = (
            Path(frappe.__file__).parent / "model" / "document.py"
        ).read_text(encoding="utf-8")
        cancel_source = document_source.split("\n\tdef _cancel(self):", 1)[1].split(
            "\n\tdef ", 1
        )[0]

        self.assertIn("self.docstatus = DocStatus.CANCELLED", cancel_source)

    def test_delivery_note_billing_query_excludes_one_hundred_percent(self):
        query_source = (
            Path(erpnext.controllers.__file__).with_name("queries.py").read_text(encoding="utf-8")
        )
        query_function_source = query_source.split(
            "def get_delivery_notes_to_be_billed(", 1
        )[1].split("\n\n@frappe.whitelist()", 1)[0]

        self.assertIn("DeliveryNote.per_billed < 100", query_function_source)


if __name__ == "__main__":
    unittest.main()
