from __future__ import annotations

import json
import unittest
from email import policy
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.parser import Parser
from types import SimpleNamespace

from moradi_custom.email_inline.email_queue import (
    MORADI_EMAIL_ACCOUNT,
    MORADI_LOGO_FILENAME,
    MORADI_REFERENCE_DOCTYPE,
    ensure_moradi_logo_on_queue,
)


PNG_BYTES = b"\x89PNG\r\n\x1a\nnon-empty-test-logo"
PDF_BYTES = b"%PDF-1.4 test invoice"
INVOICE_TEXT = "Guten Tag Testkunde, Rechnung SINV-2026-00002"


def make_message(*, include_pdf: bool = False) -> str:
    root = MIMEMultipart("mixed", policy=policy.SMTP)
    alternative = MIMEMultipart("alternative", policy=policy.SMTP)
    alternative.attach(MIMEText("Plain invoice text", "plain", "utf-8", policy=policy.SMTP))
    alternative.attach(
        MIMEText(
            f"<html><body><div>{INVOICE_TEXT}</div></body></html>",
            "html",
            "utf-8",
            policy=policy.SMTP,
        )
    )
    root.attach(alternative)

    if include_pdf:
        pdf = MIMEApplication(PDF_BYTES, _subtype="pdf", policy=policy.SMTP)
        pdf.add_header("Content-Disposition", "attachment", filename="SINV-2026-00002.pdf")
        root.attach(pdf)

    return root.as_string(policy=policy.SMTP)


def make_queue(**overrides):
    values = {
        "reference_doctype": MORADI_REFERENCE_DOCTYPE,
        "email_account": MORADI_EMAIL_ACCOUNT,
        "message": make_message(),
        "attachments": json.dumps(
            [
                {
                    "print_format_attachment": 1,
                    "print_format": "MF Sales Invoice Landscape",
                    "doctype": "Sales Invoice",
                    "name": "SINV-2026-00002",
                }
            ]
        ),
    }
    values.update(overrides)
    return SimpleNamespace(**values)


class TestMoradiEmailQueueInlineLogo(unittest.TestCase):
    def test_matching_queue_gets_cid_png_with_matching_id(self):
        queue = make_queue()
        attachments_before = queue.attachments

        self.assertTrue(ensure_moradi_logo_on_queue(queue, PNG_BYTES))
        self.assertEqual(queue.attachments, attachments_before)

        message = Parser(policy=policy.default).parsestr(queue.message)
        html = next(part.get_content() for part in message.walk() if part.get_content_type() == "text/html")
        images = [part for part in message.walk() if part.get_content_type() == "image/png"]

        self.assertEqual(len(images), 1)
        content_id = images[0]["Content-ID"].strip("<>")
        self.assertIn(f"cid:{content_id}", html)
        self.assertIn(INVOICE_TEXT, html)
        self.assertEqual(images[0].get_payload(decode=True), PNG_BYTES)
        self.assertEqual(images[0].get_content_disposition(), "inline")
        self.assertEqual(images[0].get_filename(), MORADI_LOGO_FILENAME)

    def test_existing_pdf_mime_part_is_preserved(self):
        queue = make_queue(message=make_message(include_pdf=True))

        ensure_moradi_logo_on_queue(queue, PNG_BYTES)

        message = Parser(policy=policy.default).parsestr(queue.message)
        pdf = next(part for part in message.walk() if part.get_content_type() == "application/pdf")
        self.assertEqual(pdf.get_payload(decode=True), PDF_BYTES)
        self.assertEqual(pdf.get_filename(), "SINV-2026-00002.pdf")

    def test_native_inline_logo_is_not_duplicated(self):
        queue = make_queue()

        self.assertTrue(ensure_moradi_logo_on_queue(queue, PNG_BYTES))
        first_message = queue.message
        self.assertFalse(ensure_moradi_logo_on_queue(queue, PNG_BYTES))
        self.assertEqual(queue.message, first_message)

    def test_non_moradi_account_is_unchanged(self):
        original = make_message()
        queue = make_queue(email_account="Another Account", message=original)

        self.assertFalse(ensure_moradi_logo_on_queue(queue, PNG_BYTES))
        self.assertEqual(queue.message, original)

    def test_unrelated_doctype_is_unchanged(self):
        original = make_message()
        queue = make_queue(reference_doctype="Quotation", message=original)

        self.assertFalse(ensure_moradi_logo_on_queue(queue, PNG_BYTES))
        self.assertEqual(queue.message, original)


if __name__ == "__main__":
    unittest.main()
