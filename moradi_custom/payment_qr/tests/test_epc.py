from __future__ import annotations

import unittest
from decimal import Decimal

from moradi_custom.payment_qr.eligibility import select_payable_amount
from moradi_custom.payment_qr.epc import (
    EPC_MAX_PAYLOAD_BYTES,
    EPCPayment,
    EPCValidationError,
    build_epc_payload,
    format_amount,
)

VALID_IBAN = "AT611904300234573201"
VALID_BIC = "BKAUATWW"
INVOICE = "SINV-2026-00002"


class TestEPCPayload(unittest.TestCase):
    def payment(self, **overrides) -> EPCPayment:
        values = {
            "beneficiary_name": "Musterfirma Österreich GmbH",
            "iban": VALID_IBAN,
            "bic": VALID_BIC,
            "amount": Decimal("534.76"),
            "currency": "EUR",
            "remittance": f"Rechnung {INVOICE}",
        }
        values.update(overrides)
        return EPCPayment(**values)

    def test_standard_eur_unpaid_invoice(self):
        payload = build_epc_payload(self.payment())
        self.assertIn("\nEUR534.76\n", payload)
        self.assertTrue(payload.endswith(f"Rechnung {INVOICE}"))

    def test_austrian_iban_with_spaces_is_normalized(self):
        payload = build_epc_payload(self.payment(iban="AT61 1904 3002 3457 3201"))
        self.assertIn(f"\n{VALID_IBAN}\n", payload)

    def test_bic_present(self):
        payload = build_epc_payload(self.payment(bic=" bkauatww \n"))
        self.assertEqual(payload.split("\n")[4], VALID_BIC)

    def test_bic_absent_for_eea_version_002(self):
        payload = build_epc_payload(self.payment(bic=""))
        self.assertEqual(payload.split("\n")[1], "002")
        self.assertEqual(payload.split("\n")[4], "")

    def test_partial_outstanding_amount(self):
        payload = build_epc_payload(self.payment(amount="334.76"))
        self.assertEqual(payload.split("\n")[7], "EUR334.76")

    def test_fully_paid_submitted_invoice_is_ineligible(self):
        self.assertIsNone(
            select_payable_amount(
                currency="EUR", docstatus=1, outstanding_amount=0, rounded_total=534.76, grand_total=534.76
            )
        )

    def test_non_eur_invoice_is_ineligible(self):
        self.assertIsNone(
            select_payable_amount(
                currency="USD", docstatus=1, outstanding_amount=10, rounded_total=10, grand_total=10
            )
        )

    def test_cancelled_invoice_is_ineligible(self):
        self.assertIsNone(
            select_payable_amount(
                currency="EUR", docstatus=2, outstanding_amount=10, rounded_total=10, grand_total=10
            )
        )

    def test_unicode_beneficiary_name(self):
        payload = build_epc_payload(self.payment(beneficiary_name="Bäckerei Österreich GmbH"))
        payload.encode("utf-8", errors="strict")
        self.assertIn("Bäckerei Österreich GmbH", payload)

    def test_payload_byte_length_validation(self):
        base = self.payment(beneficiary_name="Ä" * 70, remittance="Ö" * 140)
        with self.assertRaisesRegex(EPCValidationError, f"maximum is {EPC_MAX_PAYLOAD_BYTES}"):
            build_epc_payload(base)

    def test_amount_formatting(self):
        self.assertEqual(format_amount(Decimal("1234.5")), "1234.50")
        self.assertEqual(format_amount("0.009"), "0.01")
        self.assertNotIn(",", format_amount("1234.5"))

    def test_two_empty_fields_before_unstructured_remittance(self):
        lines = build_epc_payload(self.payment()).split("\n")
        self.assertEqual(lines[8:11], ["", "", f"Rechnung {INVOICE}"])

    def test_no_trailing_separator(self):
        payload = build_epc_payload(self.payment())
        self.assertFalse(payload.endswith("\n"))

    def test_draft_fallback_order(self):
        self.assertEqual(
            select_payable_amount(
                currency="EUR", docstatus=0, outstanding_amount=0, rounded_total=12.34, grand_total=12.35
            ),
            Decimal("12.34"),
        )


if __name__ == "__main__":
    unittest.main()

