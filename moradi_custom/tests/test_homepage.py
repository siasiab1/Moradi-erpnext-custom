from __future__ import annotations

import sys
import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock


frappe = sys.modules.setdefault("frappe", MagicMock())

from moradi_custom.homepage import KATALOG_ROUTE, route_root_to_katalog


class TestHomepageRouting(unittest.TestCase):
    def setUp(self):
        frappe.local = SimpleNamespace(flags=SimpleNamespace(), request=None)

    def test_get_and_head_root_are_internally_pinned_to_katalog(self):
        for method in ("GET", "HEAD"):
            with self.subTest(method=method):
                frappe.local.flags = SimpleNamespace()
                frappe.local.request = SimpleNamespace(path="/", method=method)
                route_root_to_katalog()
                self.assertEqual(frappe.local.flags.home_page, KATALOG_ROUTE)

    def test_non_root_and_post_requests_keep_standard_routing(self):
        for path, method in (("/app", "GET"), ("/katalog", "GET"), ("/", "POST")):
            with self.subTest(path=path, method=method):
                frappe.local.flags = SimpleNamespace()
                frappe.local.request = SimpleNamespace(path=path, method=method)
                route_root_to_katalog()
                self.assertFalse(hasattr(frappe.local.flags, "home_page"))


if __name__ == "__main__":
    unittest.main()
