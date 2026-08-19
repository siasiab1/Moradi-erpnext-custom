from __future__ import annotations

import sys
import unittest
from unittest.mock import MagicMock, patch

try:
    __import__("frappe")
except ModuleNotFoundError:
    sys.modules["frappe"] = MagicMock()

import moradi_custom.direct_sale.sales_invoice as sales_invoice


class DirectSaleInvoiceError(Exception):
    pass


class SalesInvoiceStub:
    def __init__(self, items):
        self.items = items

    def get(self, fieldname, default=None):
        return getattr(self, fieldname, default)


class TestDirectSaleSalesInvoiceBlock(unittest.TestCase):
    def _validate(self, items, *, direct_sale_references=None):
        direct_sale_references = direct_sale_references or {}

        def get_all(doctype, *, filters, pluck, limit_page_length):
            self.assertEqual(pluck, "name")
            self.assertEqual(limit_page_length, 1)
            direct_names = set(direct_sale_references.get(doctype, []))
            requested_names = set(filters["name"][1])
            matches = sorted(direct_names & requested_names)
            return matches[:1]

        def throw(message):
            raise DirectSaleInvoiceError(str(message))

        doc = SalesInvoiceStub(items)
        with (
            patch.object(sales_invoice, "_", side_effect=lambda message: message),
            patch.object(sales_invoice.frappe, "get_all", side_effect=get_all) as get_all_mock,
            patch.object(sales_invoice.frappe, "throw", side_effect=throw),
        ):
            sales_invoice.validate_direct_sale_invoice_block(doc)
        return get_all_mock

    def test_invoice_from_official_sales_order_is_allowed(self):
        get_all = self._validate([{"sales_order": "SO-OFFICIAL-1"}])

        get_all.assert_called_once()

    def test_invoice_from_official_delivery_note_is_allowed(self):
        get_all = self._validate([{"delivery_note": "DN-OFFICIAL-1"}])

        get_all.assert_called_once()

    def test_invoice_from_direct_sale_sales_order_is_blocked(self):
        with self.assertRaisesRegex(DirectSaleInvoiceError, sales_invoice.DIRECT_SALE_INVOICE_ERROR):
            self._validate(
                [{"sales_order": "SO-DIRECT-1"}],
                direct_sale_references={"Sales Order": ["SO-DIRECT-1"]},
            )

    def test_invoice_from_direct_sale_delivery_note_is_blocked_when_client_is_bypassed(self):
        with self.assertRaisesRegex(DirectSaleInvoiceError, sales_invoice.DIRECT_SALE_INVOICE_ERROR):
            self._validate(
                [{"delivery_note": "DN-DIRECT-1"}],
                direct_sale_references={"Delivery Note": ["DN-DIRECT-1"]},
            )

    def test_mixed_official_and_direct_sale_references_are_blocked(self):
        with self.assertRaisesRegex(DirectSaleInvoiceError, sales_invoice.DIRECT_SALE_INVOICE_ERROR):
            self._validate(
                [
                    {"sales_order": "SO-OFFICIAL-1"},
                    {"sales_order": "SO-DIRECT-1"},
                ],
                direct_sale_references={"Sales Order": ["SO-DIRECT-1"]},
            )

    def test_invoice_without_sales_order_or_delivery_note_references_is_unaffected(self):
        get_all = self._validate([{}, {"sales_order": "", "delivery_note": None}])

        get_all.assert_not_called()


if __name__ == "__main__":
    unittest.main()
