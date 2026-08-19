from __future__ import annotations

import sys
import unittest
from unittest.mock import MagicMock

try:
    __import__("frappe")
except ModuleNotFoundError:
    sys.modules["frappe"] = MagicMock()

from moradi_custom.direct_sale.sales_order import set_direct_sale_billing_complete


class SalesOrderStub:
    def __init__(self, billing_mode, *, per_billed=0, per_delivered=0, status="Draft"):
        self.custom_billing_mode = billing_mode
        self.per_billed = per_billed
        self.per_delivered = per_delivered
        self.status = status

    def get(self, fieldname, default=None):
        return getattr(self, fieldname, default)

    def set(self, fieldname, value):
        setattr(self, fieldname, value)


class TestDirectSaleSalesOrder(unittest.TestCase):
    def test_official_sales_order_billing_percentage_is_unchanged(self):
        doc = SalesOrderStub("Official", per_billed=37)

        set_direct_sale_billing_complete(doc)

        self.assertEqual(doc.per_billed, 37)

    def test_direct_sale_sales_order_is_billing_complete(self):
        doc = SalesOrderStub("Direct Sale")

        set_direct_sale_billing_complete(doc)

        self.assertEqual(doc.per_billed, 100)

    def test_direct_sale_hook_is_idempotent_across_save_submit_and_amend(self):
        for initial_percentage in (None, 0, 50, 100):
            with self.subTest(initial_percentage=initial_percentage):
                doc = SalesOrderStub("Direct Sale", per_billed=initial_percentage)

                set_direct_sale_billing_complete(doc)
                set_direct_sale_billing_complete(doc)

                self.assertEqual(doc.per_billed, 100)

    def test_hook_does_not_change_delivery_percentage_or_status(self):
        doc = SalesOrderStub(
            "Direct Sale",
            per_billed=0,
            per_delivered=42,
            status="To Deliver and Bill",
        )

        set_direct_sale_billing_complete(doc)

        self.assertEqual(doc.per_delivered, 42)
        self.assertEqual(doc.status, "To Deliver and Bill")


if __name__ == "__main__":
    unittest.main()
