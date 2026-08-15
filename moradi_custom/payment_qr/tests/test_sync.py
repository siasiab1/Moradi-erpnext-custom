from __future__ import annotations

import unittest
from unittest.mock import Mock, patch

import moradi_custom.payment_qr.sync as sync


class TestSafeSyncSalesInvoice(unittest.TestCase):
    def setUp(self):
        self.invoice = Mock()
        self.invoice.name = "SINV-QA-GRACEFUL-FAILURE"

    def test_unexpected_generation_failure_clears_stale_qr(self):
        with (
            patch.object(sync, "sync_sales_invoice", side_effect=RuntimeError("simulated failure")),
            patch.object(sync, "clear_payment_qr") as clear_mock,
            patch.object(sync.frappe, "logger"),
        ):
            result = sync.safe_sync_sales_invoice(self.invoice)

        self.assertFalse(result)
        clear_mock.assert_called_once_with(self.invoice)

    def test_clear_failure_does_not_block_document_operation(self):
        with (
            patch.object(sync, "sync_sales_invoice", side_effect=RuntimeError("simulated failure")),
            patch.object(sync, "clear_payment_qr", side_effect=RuntimeError("simulated clear failure")),
            patch.object(sync.frappe, "logger") as logger_mock,
        ):
            result = sync.safe_sync_sales_invoice(self.invoice)

        self.assertFalse(result)
        logger_mock.return_value.exception.assert_called()


if __name__ == "__main__":
    unittest.main()
