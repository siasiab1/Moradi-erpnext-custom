from __future__ import annotations

import copy
import unittest

from moradi_custom.invoice_precision_layout import (
    CSS_SENTINEL,
    CONTINUATION_SPACING_PX,
    CUSTOMER_MINIMUM_HEIGHT,
    HEADER_ASSET_FILENAME,
    TOTALS_JINJA,
    patch_precision_layout,
)


HEADER_IMAGE = {
    "name": "candidate-file-id",
    "file_name": HEADER_ASSET_FILENAME,
    "file_url": f"/files/{HEADER_ASSET_FILENAME}",
    "modified": "2026-08-17 00:00:00",
}


def layout_nodes():
    return [
        {
            "id": "MFHeaderFinal2026",
            "type": "image",
            "image": {"name": "original", "file_url": "/files/original.png"},
            "startX": 0,
            "startY": 0,
            "width": 1122.5196850527,
            "height": 170.0787401595,
            "imageFit": "contain",
        },
        {
            "id": "MFMeta2026",
            "dynamicContent": [
                {"fieldname": "MFInfoMetaRow12026", "value": "invoice"},
                {"fieldname": "MFInfoMetaRow22026", "value": "customer"},
                {
                    "fieldname": "MFInfoMetaRow32026",
                    "value": (
                        '<span style="display:inline-block;width:105px;font-weight:700;">'
                        "KD.USt-IdNr.:</span><span>{{ doc.tax_id or '' }}</span>"
                    ),
                    "style": {"fontWeight": "500"},
                },
                {"fieldname": "MFInfoMetaRow42026", "value": "company-tax"},
                {"fieldname": "MFInfoMetaRow52026", "value": "delivery-date"},
                {"fieldname": "MFInfoMetaRow62026", "value": "posting-date"},
            ],
        },
        {
            "id": "lKYrdtTGiP",
            "height": 60.05397415161133,
            "dynamicContent": [
                {"fieldname": "MFInfoCustomerName2026", "value": "name"},
                {"fieldname": "MFInfoCustomerAddress2026", "value": "address"},
            ],
        },
        {
            "id": "rMNLvdXAIH",
            "type": "table",
            "startY": 292.9090881347656,
            "columns": [{"label": "Items"}],
        },
    ]


class TestInvoicePrecisionLayout(unittest.TestCase):
    def setUp(self):
        self.editor = [{"type": "page", "childrens": layout_nodes()}]
        self.compiled = {
            "body": [{"type": "page", "childrens": copy.deepcopy(layout_nodes())}],
            "footer": {"lastPage": [{"id": "MFFooterLogo"}]},
        }
        self.settings = {"userProvidedJinja": "legacy"}

    def test_isolated_layout_and_dynamic_totals_patch(self):
        editor_before = copy.deepcopy(self.editor)
        compiled_before = copy.deepcopy(self.compiled)
        changed, css = patch_precision_layout(
            self.editor, self.compiled, self.settings, "existing-css", HEADER_IMAGE
        )

        self.assertTrue(changed)
        for layout in (self.editor, self.compiled["body"]):
            customer = find(layout, "lKYrdtTGiP")
            meta = find(layout, "MFMeta2026")
            self.assertEqual(
                [row["fieldname"] for row in customer["dynamicContent"]],
                [
                    "MFInfoCustomerName2026",
                    "MFInfoCustomerAddress2026",
                ],
            )
            address_value = customer["dynamicContent"][1]["value"]
            self.assertIn('data-mf-customer-tax-id="v1"', address_value)
            self.assertIn("margin-top:-14px", address_value)
            self.assertIn("width:auto;margin-right:6px", address_value)
            self.assertIn("{{ doc.tax_id or '' }}", address_value)
            self.assertNotIn(
                "MFInfoMetaRow32026",
                [row["fieldname"] for row in meta["dynamicContent"]],
            )
            self.assertEqual(
                [row["fieldname"] for row in meta["dynamicContent"]],
                [
                    "MFInfoMetaRow12026",
                    "MFInfoMetaRow22026",
                    "MFInfoMetaRow42026",
                    "MFInfoMetaRow52026",
                    "MFInfoMetaRow62026",
                ],
            )
            self.assertEqual(customer["height"], CUSTOMER_MINIMUM_HEIGHT)
            header = find(layout, "MFHeaderFinal2026")
            self.assertEqual(header["image"], HEADER_IMAGE)
            self.assertEqual(header["startX"], 0)
            self.assertEqual(header["startY"], 0)
            self.assertEqual(header["width"], 1122.5196850527)
            self.assertEqual(header["height"], 170.0787401595)
            self.assertEqual(header["imageFit"], "contain")

        self.assertAlmostEqual(
            find(self.editor, "rMNLvdXAIH")["startY"],
            find(editor_before, "rMNLvdXAIH")["startY"] - CONTINUATION_SPACING_PX,
        )
        self.assertEqual(
            find(self.editor, "rMNLvdXAIH")["columns"],
            find(editor_before, "rMNLvdXAIH")["columns"],
        )
        self.assertEqual(
            self.compiled["footer"], compiled_before["footer"]
        )
        self.assertEqual(self.settings["userProvidedJinja"], TOTALS_JINJA)
        self.assertIn(CSS_SENTINEL, css)
        self.assertIn(".printTable > thead::before", css)
        self.assertIn("height: 17px", css)
        self.assertIn("padding-top: 11px", css)
        self.assertIn("padding-top: 8.75px", css)

    def test_patch_is_idempotent(self):
        _, css = patch_precision_layout(
            self.editor, self.compiled, self.settings, "", HEADER_IMAGE
        )
        snapshot = copy.deepcopy((self.editor, self.compiled, self.settings, css))
        changed, css = patch_precision_layout(
            self.editor, self.compiled, self.settings, css, HEADER_IMAGE
        )
        self.assertFalse(changed)
        self.assertEqual((self.editor, self.compiled, self.settings, css), snapshot)
        self.assertEqual(css.count(CSS_SENTINEL), 1)

    def test_totals_jinja_has_no_rate_whitelist(self):
        self.assertIn("for tax in doc.taxes", TOTALS_JINJA)
        self.assertIn("tax.tax_amount", TOTALS_JINJA)
        self.assertIn("item.item_tax_rate", TOTALS_JINJA)
        self.assertIn("json.loads", TOTALS_JINJA)
        self.assertIn("rate_label", TOTALS_JINJA)
        self.assertIn('doc.custom_shipping_cost or 0) > 0', TOTALS_JINJA)
        self.assertNotIn('item_tax_template == "10% - MF"', TOTALS_JINJA)
        self.assertNotIn('item_tax_template == "20% - MF"', TOTALS_JINJA)


def find(node, element_id):
    if isinstance(node, dict):
        if node.get("id") == element_id:
            return node
        for value in node.values():
            if found := find(value, element_id):
                return found
    elif isinstance(node, list):
        for value in node:
            if found := find(value, element_id):
                return found
    return None


if __name__ == "__main__":
    unittest.main()
