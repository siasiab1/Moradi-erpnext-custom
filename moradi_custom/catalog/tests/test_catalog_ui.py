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

    def test_category_tree_is_collapsible_recursive_and_keyboard_accessible(self):
        self.assertIn('role="tree"', self.html)
        self.assertIn('toggle.setAttribute("aria-expanded"', self.javascript)
        self.assertIn('childGroup.hidden = !expanded', self.javascript)
        self.assertIn('renderGroupNodes(children, childGroup, depth + 1)', self.javascript)
        self.assertIn('event.key === "ArrowRight"', self.javascript)
        self.assertIn('event.key === "ArrowLeft"', self.javascript)
        self.assertIn("for (const node of (filterData.item_groups || []))", self.javascript)
        self.assertNotIn("filterData.item_groups || []).slice", self.javascript)

    def test_packaging_filter_is_populated_from_erpnext_uom_data(self):
        self.assertNotIn('value="carton"', self.html)
        self.assertNotIn('value="single"', self.html)
        self.assertIn('renderChoiceOptions("packaging", filterData.packaging || []', self.javascript)
        self.assertIn('else if (key === "packaging") label.textContent = entry.uom', self.javascript)

    def test_mockup_layout_is_preserved_without_limiting_dynamic_categories(self):
        for marker in (
            'class="mk-category-strip"',
            'class="mk-filter-options"',
            'class="mk-card__facts"',
            'data-card-details',
            'data-i18n="sort_by"',
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.html)
        self.assertIn("grid-template-columns: minmax(112px, 44%)", self.css)
        self.assertIn("object-fit: contain", self.css)
        self.assertIn("for (const node of (filterData.item_groups || []))", self.javascript)
        self.assertNotIn("quickCategories", self.javascript)
        self.assertNotIn(".slice(0, 5)", self.javascript)
        self.assertNotIn(".slice(0, 7)", self.javascript)

    def test_unknown_category_icons_use_generic_presentation_only(self):
        self.assertIn('let type = "generic"', self.javascript)
        self.assertIn('generic:', self.javascript)
        self.assertNotIn("selected.length === 5", self.javascript)

    def test_customer_picker_is_a_debounced_accessible_combobox(self):
        self.assertIn('role="combobox"', self.html)
        self.assertIn('role="listbox"', self.html)
        self.assertNotIn("<datalist", self.html)
        self.assertIn('}, 300));', self.javascript)
        self.assertIn('event.key === "ArrowDown"', self.javascript)
        self.assertIn('event.key === "Enter"', self.javascript)

    def test_order_cards_have_stepper_and_whole_number_rules(self):
        self.assertIn("data-qty-minus", self.html)
        self.assertIn("data-qty-plus", self.html)
        self.assertIn('dataset.wholeNumber', self.javascript)
        self.assertIn('!Number.isInteger(qty)', self.javascript)

    def test_self_hosted_variable_fonts_and_licenses_exist(self):
        inter = ROOT / "moradi_custom" / "public" / "fonts" / "inter"
        vazirmatn = ROOT / "moradi_custom" / "public" / "fonts" / "vazirmatn"
        self.assertGreater((inter / "InterVariable.woff2").stat().st_size, 100_000)
        self.assertGreater((vazirmatn / "Vazirmatn-Variable.woff2").stat().st_size, 50_000)
        self.assertIn("SIL OPEN FONT LICENSE", (inter / "OFL-1.1.txt").read_text(encoding="utf-8"))
        self.assertIn("SIL OPEN FONT LICENSE", (vazirmatn / "OFL-1.1.txt").read_text(encoding="utf-8"))
        self.assertIn('font-family: "InterVariable"', self.css)
        self.assertIn('font-family: "Vazirmatn"', self.css)
        self.assertIn("font-display: swap", self.css)


if __name__ == "__main__":
    unittest.main()
