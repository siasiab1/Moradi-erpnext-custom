from __future__ import annotations

import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]


class TestCatalogUISanity(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page_html = (ROOT / "moradi_custom" / "www" / "katalog.html").read_text(encoding="utf-8")
        cls.header = (ROOT / "moradi_custom" / "templates" / "includes" / "moradi_site_header.html").read_text(encoding="utf-8")
        cls.footer = (ROOT / "moradi_custom" / "templates" / "includes" / "moradi_site_footer.html").read_text(encoding="utf-8")
        cls.html = cls.page_html + cls.header + cls.footer
        cls.css = (ROOT / "moradi_custom" / "public" / "css" / "moradi-katalog.css").read_text(encoding="utf-8")
        cls.javascript = (ROOT / "moradi_custom" / "public" / "js" / "moradi-katalog.js").read_text(encoding="utf-8")
        cls.i18n = (ROOT / "moradi_custom" / "public" / "js" / "moradi-site-i18n.js").read_text(encoding="utf-8")
        cls.about_html = (ROOT / "moradi_custom" / "www" / "ueber_uns.html").read_text(encoding="utf-8")
        cls.about_javascript = (ROOT / "moradi_custom" / "public" / "js" / "moradi-about.js").read_text(encoding="utf-8")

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

    def test_customer_picker_is_a_debounced_accessible_combobox(self):
        self.assertIn('role="combobox"', self.html)
        self.assertIn('role="listbox"', self.html)
        self.assertNotIn("<datalist", self.html)
        self.assertIn('}, 300));', self.javascript)
        self.assertIn('event.key === "ArrowDown"', self.javascript)
        self.assertIn('event.key === "Enter"', self.javascript)

    def test_final_layout_has_one_header_search_and_no_hero(self):
        self.assertEqual(self.html.count("data-search-form"), 1)
        self.assertLess(self.header.index("data-search-form"), self.header.index("</header>"))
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

    def test_header_layout_reserves_intrinsic_navigation_width(self):
        self.assertIn("grid-template-columns: 200px minmax(240px, 1fr) max-content", self.css)
        self.assertIn("grid-template-columns: 170px minmax(260px, 1fr) max-content", self.css)
        self.assertIn(".mk-search { min-width: 0;", self.css)
        self.assertIn(".mk-nav { min-width: 0;", self.css)
        self.assertNotIn("minmax(340px, 1fr) minmax(420px, 580px) minmax(340px, 1fr)", self.css)

    def test_all_header_modes_use_localized_labels(self):
        expected = {
            "catalog": ("Katalog", "کاتالوگ"),
            "about": ("Über uns", "درباره ما"),
            "contact": ("Kontakt", "تماس با ما"),
            "login": ("Anmelden", "ورود"),
            "logout": ("Abmelden", "خروج"),
            "my_orders": ("Meine Bestellungen", "سفارش‌های من"),
            "my_invoices": ("Meine Rechnungen", "فاکتورهای من"),
            "search": ("Suchen", "جستجو"),
        }
        for key, labels in expected.items():
            with self.subTest(key=key):
                self.assertIn(f'data-i18n="{key}"', self.header)
                self.assertIn(f'{key}: "{labels[0]}"', self.i18n)
                self.assertIn(f'{key}: "{labels[1]}"', self.i18n)
        self.assertIn('desk: "Moradifood Desk"', self.i18n)
        self.assertIn("{% if customer_mode %}", self.header)
        self.assertIn("{% elif can_access_desk %}", self.header)

    def test_search_and_customer_labels_have_required_persian_translations(self):
        for text in (
            'search_placeholder: "شماره کالا، محصول، برند یا دسته‌بندی"',
            'customer_order: "سفارش مشتری"',
            'customer_order_hint: "انتخاب کالا و ارسال به‌صورت پیش‌نویس سفارش."',
            'cart: "سبد خرید"',
            'submit_order: "ارسال سفارش"',
            'sort_by: "مرتب‌سازی بر اساس:"',
            'all_categories: "همه دسته‌بندی‌ها"',
            'all_brands: "همه برندها"',
            'availability: "موجودی"',
            'reset_filters: "بازنشانی فیلترها"',
        ):
            with self.subTest(text=text):
                self.assertIn(text, self.i18n)

    def test_footer_information_blocks_are_not_links_and_contact_targets_about(self):
        self.assertEqual(self.footer.count('<div class="mk-footer__service">'), 2)
        self.assertNotIn('<a class="mk-footer__service"', self.footer)
        self.assertIn('<a class="mk-footer__contact" href="/ueber-uns"', self.footer)
        for text in (
            'service_catalog: "کاتالوگ محصولات"',
            'service_orders: "سفارش‌ها و فاکتورها"',
            'service_support: "تماس و پشتیبانی"',
            'service_support_text: "تیم ما با خوشحالی پاسخگوی شماست."',
        ):
            self.assertIn(text, self.i18n)

    def test_about_page_is_one_localized_rtl_capable_route(self):
        self.assertIn('<title>Über uns | Moradi Food</title>', self.about_html)
        self.assertIn('href="tel:+436602090000"', self.about_html)
        self.assertIn("Logistikstraße 7", self.about_html)
        self.assertNotIn("mailto:", self.about_html)
        self.assertIn('document.documentElement.dir = language === "fa" ? "rtl" : "ltr"', self.about_javascript)
        self.assertIn('document.title = `${t("about_title")} | Moradi Food`', self.about_javascript)
        for key in ("about_title", "about_company_text", "focus_heading", "contact_heading", "about_meta"):
            self.assertEqual(self.about_html.count(f'data-i18n="{key}"'), 1 if key != "about_meta" else 0)
            self.assertGreaterEqual(self.i18n.count(f"{key}:"), 2)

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
