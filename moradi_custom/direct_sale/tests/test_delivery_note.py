from __future__ import annotations

import sys
import unittest
from unittest.mock import MagicMock, patch

try:
    __import__("frappe")
except ModuleNotFoundError:
    sys.modules["frappe"] = MagicMock()

import moradi_custom.direct_sale.delivery_note as delivery_note


class DeliveryNoteStub:
    def __init__(self, sales_orders, billing_mode=None):
        self.items = [
            {"against_sales_order": sales_order}
            for sales_order in sales_orders
        ]
        self.custom_billing_mode = billing_mode

    def get(self, fieldname, default=None):
        return getattr(self, fieldname, default)

    def set(self, fieldname, value):
        setattr(self, fieldname, value)


class TestDeliveryNoteBillingMode(unittest.TestCase):
    def _sync(self, order_modes, *, initial_mode=None, item_orders=None):
        if item_orders is None:
            item_orders = list(order_modes)
        doc = DeliveryNoteStub(item_orders, initial_mode)
        rows = [
            {"name": name, "custom_billing_mode": mode}
            for name, mode in order_modes.items()
        ]
        with patch.object(delivery_note.frappe, "get_all", return_value=rows) as get_all:
            delivery_note.sync_billing_mode(doc)
        return doc, get_all

    def test_one_official_sales_order_corrects_blank_mode(self):
        doc, _ = self._sync(
            {"SO-OFFICIAL-1": "Official"},
            initial_mode=None,
        )

        self.assertEqual(doc.custom_billing_mode, "Official")

    def test_one_direct_sale_sales_order_corrects_blank_mode(self):
        doc, _ = self._sync(
            {"SO-DIRECT-1": "Direct Sale"},
            initial_mode=None,
        )

        self.assertEqual(doc.custom_billing_mode, "Direct Sale")

    def test_multiple_direct_sale_orders_set_direct_sale(self):
        doc, get_all = self._sync(
            {
                "SO-DIRECT-1": "Direct Sale",
                "SO-DIRECT-2": "Direct Sale",
            },
            item_orders=["SO-DIRECT-2", "", "SO-DIRECT-1", "SO-DIRECT-2"],
        )

        self.assertEqual(doc.custom_billing_mode, "Direct Sale")
        get_all.assert_called_once_with(
            "Sales Order",
            filters={"name": ["in", ["SO-DIRECT-1", "SO-DIRECT-2"]]},
            fields=["name", "custom_billing_mode"],
            limit_page_length=0,
        )

    def test_multiple_official_orders_set_official(self):
        doc, _ = self._sync(
            {
                "SO-OFFICIAL-1": "Official",
                "SO-OFFICIAL-2": "Official",
            }
        )

        self.assertEqual(doc.custom_billing_mode, "Official")

    def test_mixed_billing_modes_raise_validation_error(self):
        doc = DeliveryNoteStub(["SO-OFFICIAL-1", "SO-DIRECT-1"])
        rows = [
            {"name": "SO-OFFICIAL-1", "custom_billing_mode": "Official"},
            {"name": "SO-DIRECT-1", "custom_billing_mode": "Direct Sale"},
        ]
        with (
            patch.object(delivery_note.frappe, "get_all", return_value=rows),
            patch.object(delivery_note, "_", side_effect=lambda message: message),
            patch.object(
                delivery_note.frappe,
                "throw",
                side_effect=RuntimeError("mixed billing modes"),
            ) as throw,
        ):
            with self.assertRaisesRegex(RuntimeError, "mixed billing modes"):
                delivery_note.sync_billing_mode(doc)

        throw.assert_called_once_with(delivery_note.MIXED_BILLING_MODE_ERROR)

    def test_no_linked_sales_order_requires_billing_mode(self):
        doc = DeliveryNoteStub([None, ""], billing_mode=None)

        with (
            patch.object(delivery_note.frappe, "get_all") as get_all,
            patch.object(delivery_note, "_", side_effect=lambda message: message),
            patch.object(
                delivery_note.frappe,
                "throw",
                side_effect=RuntimeError("billing mode required"),
            ) as throw,
        ):
            with self.assertRaisesRegex(RuntimeError, "billing mode required"):
                delivery_note.sync_billing_mode(doc)

        throw.assert_called_once_with(delivery_note.BILLING_MODE_REQUIRED_ERROR)
        get_all.assert_not_called()

    def test_no_linked_sales_order_allows_direct_sale(self):
        doc = DeliveryNoteStub([], billing_mode="Direct Sale")

        with (
            patch.object(delivery_note.frappe, "get_all") as get_all,
            patch.object(delivery_note.frappe, "throw") as throw,
        ):
            delivery_note.sync_billing_mode(doc)

        self.assertEqual(doc.custom_billing_mode, "Direct Sale")
        throw.assert_not_called()
        get_all.assert_not_called()

    def test_no_linked_sales_order_allows_official(self):
        doc = DeliveryNoteStub([], billing_mode="Official")

        with (
            patch.object(delivery_note.frappe, "get_all") as get_all,
            patch.object(delivery_note.frappe, "throw") as throw,
        ):
            delivery_note.sync_billing_mode(doc)

        self.assertEqual(doc.custom_billing_mode, "Official")
        throw.assert_not_called()
        get_all.assert_not_called()

    def test_no_linked_sales_order_rejects_unexpected_mode(self):
        doc = DeliveryNoteStub([], billing_mode="Unexpected")

        with (
            patch.object(delivery_note.frappe, "get_all") as get_all,
            patch.object(delivery_note, "_", side_effect=lambda message: message),
            patch.object(
                delivery_note.frappe,
                "throw",
                side_effect=RuntimeError("invalid billing mode"),
            ) as throw,
        ):
            with self.assertRaisesRegex(RuntimeError, "invalid billing mode"):
                delivery_note.sync_billing_mode(doc)

        throw.assert_called_once_with(delivery_note.INVALID_BILLING_MODE_ERROR)
        get_all.assert_not_called()

    def test_blank_sales_order_billing_mode_is_treated_as_official(self):
        doc, _ = self._sync({"SO-LEGACY-1": ""})

        self.assertEqual(doc.custom_billing_mode, "Official")

    def test_manual_conflicting_billing_mode_is_corrected(self):
        doc, _ = self._sync(
            {"SO-DIRECT-1": "Direct Sale"},
            initial_mode="Official",
        )

        self.assertEqual(doc.custom_billing_mode, "Direct Sale")


if __name__ == "__main__":
    unittest.main()
