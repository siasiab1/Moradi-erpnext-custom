from __future__ import annotations

import unittest
from decimal import Decimal
from io import BytesIO

from moradi_custom.payment_qr.epc import EPCPayment, build_epc_payload
from moradi_custom.payment_qr.qr_image import generate_qr_png


class TestQRImage(unittest.TestCase):
    def test_independent_decoder_matches_payload_byte_for_byte(self):
        try:
            from PIL import Image
            from pyzbar.pyzbar import decode
        except ImportError as exc:
            self.skipTest(f"pyzbar test extra is not installed: {exc}")

        payload = build_epc_payload(
            EPCPayment(
                beneficiary_name="Musterfirma Österreich GmbH",
                iban="AT611904300234573201",
                bic="BKAUATWW",
                amount=Decimal("534.76"),
                remittance="Rechnung SINV-2026-00002",
            )
        )
        image = Image.open(BytesIO(generate_qr_png(payload)))
        results = decode(image)
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].data, payload.encode("utf-8"))
