from __future__ import annotations

import unittest
from hashlib import sha256
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


class TestCatalogUISanity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "moradi_custom" / "www" / "katalog.html").read_text(encoding="utf-8")
        cls.css = (ROOT / "moradi_custom" / "public" / "css" / "moradi-katalog.css").read_text(encoding="utf-8")
        cls.javascript = (ROOT / "moradi_custom" / "public" / "js" / "moradi-katalog.js").read_text(encoding="utf-8")
        cls.auth_javascript = (ROOT / "moradi_custom" / "public" / "js" / "moradi-katalog-auth.js").read_text(encoding="utf-8")
        cls.context_python = (ROOT / "moradi_custom" / "www" / "katalog.py").read_text(encoding="utf-8")

    def test_approved_catalog_css_and_product_javascript_are_frozen(self):
        def digest(path):
            return sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()

        public = ROOT / "moradi_custom" / "public"
        self.assertEqual(digest(public / "css" / "moradi-katalog.css"), "33ef26226768b2aa740cbda3f05baf2a34c47afa61a64478c624440c001b7ebd")
        self.assertEqual(digest(public / "js" / "moradi-katalog.js"), "7f40922171ebabb39ee07cd05ec13d1ad07a948205365b576badac53d035a32b")
        self.assertEqual(digest(public / "js" / "moradi-katalog-api.js"), "ae1913c77a7cbdc1b633a8928d2d5dda30eec1a5e4ffd3055b70d4e1dbd27505")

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

    def test_authentication_navigation_is_server_classified(self):
        self.assertIn("{% if customer_mode %}", self.html)
        self.assertIn("{% elif can_access_desk %}", self.html)
        self.assertIn('href="/orders"', self.html)
        self.assertIn('href="/invoices"', self.html)
        self.assertIn('href="/app"', self.html)
        self.assertIn("Moradifood Desk", self.html)
        self.assertIn('href="/login?redirect-to=/"', self.html)
        self.assertNotIn('href="/customer"', self.html)
        self.assertNotIn('href="/login?redirect-to=/katalog"', self.html)

    def test_logout_uses_standard_frappe_endpoint_then_root(self):
        self.assertIn('fetch("/api/method/logout"', self.auth_javascript)
        self.assertIn('window.location.replace("/")', self.auth_javascript)

    def test_root_is_canonical_and_public_catalog_links_use_root(self):
        self.assertIn('<link rel="canonical" href="{{ canonical_url }}">', self.html)
        self.assertIn("get_host_name_from_request", self.context_python)
        self.assertNotIn('href="/katalog"', self.html)

    def test_category_tree_is_collapsible_recursive_and_keyboard_accessible(self):
        self.assertIn('role="tree"', self.html)
        self.assertIn('toggle.setAttribute("aria-expanded"', self.javascript)
        self.assertIn('childGroup.hidden = !expanded', self.javascript)
        self.assertIn('renderGroupNodes(children, childGroup, depth + 1)', self.javascript)
        self.assertIn('event.key === "ArrowRight"', self.javascript)
        self.assertIn('event.key === "ArrowLeft"', self.javascript)

    def test_customer_picker_is_a_debounced_accessible_combobox(self):
        self.assertIn('role="combobox"', self.html)
        self.assertIn('role="listbox"', self.html)
        self.assertNotIn("<datalist", self.html)
        self.assertIn('}, 300));', self.javascript)
        self.assertIn('event.key === "ArrowDown"', self.javascript)
        self.assertIn('event.key === "Enter"', self.javascript)

    def test_final_layout_has_one_header_search_and_no_hero(self):
        self.assertEqual(self.html.count("data-search-form"), 1)
        self.assertLess(self.html.index("data-search-form"), self.html.index("</header>"))
        self.assertNotIn('class="mk-intro"', self.html)
        self.assertNotIn("Moradi Food · Österreich", self.html)
        self.assertNotIn("Unser Sortiment", self.html)
        self.assertNotIn("Ausgewählte Lebensmittel für Gastronomie, Handel und Großverbraucher.", self.html)

    def test_all_root_categories_render_in_wrapping_grid_without_scroll(self):
        self.assertIn("return [...(nodes || [])];", self.javascript)
        self.assertNotIn("selected.slice(0, 5)", self.javascript)
        self.assertIn("grid-template-columns: repeat(6, minmax(0, 1fr))", self.css)
        self.assertNotIn("overflow-x: auto", self.css)
        self.assertNotIn("overflow-x: scroll", self.css)

    def test_sidebar_tree_has_no_dedicated_scroll_and_packaging_filter_is_removed(self):
        self.assertNotIn(".mk-category-tree { max-height", self.css)
        self.assertIn("data-brand-block", self.html)
        self.assertNotIn('document.querySelector("[data-brand-block]").hidden', self.javascript)
        self.assertIn('t("all_brands")', self.javascript)
        self.assertNotIn('data-filter-options="packaging"', self.html)
        self.assertNotIn('renderChoiceOptions("packaging"', self.javascript)
        self.assertNotIn('packaging: ""', self.javascript)
        self.assertIn('class="mk-card__packaging"', self.html)

    def test_footer_has_light_service_band_and_green_legal_band(self):
        self.assertIn('class="mk-footer__upper"', self.html)
        self.assertIn('class="mk-footer__lower"', self.html)
        self.assertIn('href="/agb"', self.html)
        self.assertIn('href="/privacy"', self.html)
        self.assertIn('href="/impressum"', self.html)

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
