from __future__ import annotations

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

sys.modules.setdefault("frappe", MagicMock())

from moradi_custom.login_branding import (
    LOGIN_LOGO_URL,
    LOGIN_STYLESHEET_URL,
    PORTAL_STYLESHEET_URL,
    is_customer_portal_route,
    update_website_context,
)


class AttrDict(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__


class TestWebsiteBranding(unittest.TestCase):
    def test_customer_portal_list_and_detail_routes_are_recognized(self):
        for route in (
            "orders",
            "/quotations/QUO-0001",
            "invoices/ACC-SINV-0001",
            "/issues/ISS-0001/",
            "shipments",
            "addresses/ADDR-0001",
            "project/PROJ-0001",
            "tasks/TASK-0001",
            "timesheets",
            "material-requests/MAT-MR-0001",
            "me",
            "customer",
        ):
            with self.subTest(route=route):
                self.assertTrue(is_customer_portal_route(route))

    def test_non_customer_website_and_desk_routes_are_excluded(self):
        for route in (
            "",
            "/",
            "login",
            "app",
            "desk",
            "admin",
            "products",
            "katalog",
            "purchase-orders",
            "purchase-invoices",
            "supplier-quotations",
            "rfq",
        ):
            with self.subTest(route=route):
                self.assertFalse(is_customer_portal_route(route))

    @patch("moradi_custom.login_branding.frappe")
    def test_portal_route_adds_only_the_portal_stylesheet(self, frappe):
        frappe.local = SimpleNamespace(path="invoices/ACC-SINV-0001")
        context = AttrDict(web_include_css=["/assets/existing.css"])

        update_website_context(context)
        update_website_context(context)

        self.assertEqual(
            context.web_include_css,
            ["/assets/existing.css", PORTAL_STYLESHEET_URL],
        )
        self.assertNotIn(LOGIN_STYLESHEET_URL, context.web_include_css)
        self.assertNotIn("logo", context)

    @patch("moradi_custom.login_branding.frappe")
    def test_login_branding_remains_isolated(self, frappe):
        frappe.local = SimpleNamespace(path="login")
        context = AttrDict()

        update_website_context(context)

        self.assertEqual(context.logo, LOGIN_LOGO_URL)
        self.assertEqual(context.web_include_css, [LOGIN_STYLESHEET_URL])
        self.assertNotIn(PORTAL_STYLESHEET_URL, context.web_include_css)

    @patch("moradi_custom.login_branding.frappe")
    def test_homepage_is_unchanged(self, frappe):
        frappe.local = SimpleNamespace(path="")
        context = AttrDict(web_include_css=["/assets/existing.css"])

        update_website_context(context)

        self.assertEqual(context, {"web_include_css": ["/assets/existing.css"]})


if __name__ == "__main__":
    unittest.main()
