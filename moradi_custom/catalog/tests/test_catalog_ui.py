from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


class TestCatalogUISanity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "moradi_custom" / "www" / "katalog.html").read_text(encoding="utf-8")
        cls.css = (ROOT / "moradi_custom" / "public" / "css" / "moradi-katalog.css").read_text(encoding="utf-8")
        cls.javascript = (ROOT / "moradi_custom" / "public" / "js" / "moradi-katalog.js").read_text(encoding="utf-8")

    def test_logo_uses_official_asset_and_contain_layout(self):
        self.assertIn('/assets/moradi_custom/images/moradi-logo.jpg', self.html)
        self.assertIn('class="mk-logo"', self.html)
        self.assertIn("object-fit: contain", self.css)
        self.assertIn("overflow: visible", self.css)

    def test_required_catalog_dom_and_language_controls_exist(self):
        for marker in (
            'data-language="de"', 'data-language="fa"', 'data-category-tree',
            'data-card-uom', 'data-card-qty', 'data-add-cart', 'data-create-document',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.html)
        self.assertIn('document.documentElement.dir = language === "fa" ? "rtl" : "ltr"', self.javascript)

    def test_guest_controls_depend_on_server_user_mode(self):
        self.assertIn('data-user-mode="{{ user_mode }}"', self.html)
        self.assertIn("const orderMode = sellerMode || customerMode", self.javascript)


if __name__ == "__main__":
    unittest.main()
