from __future__ import annotations

import sys
import unittest
from types import ModuleType, SimpleNamespace
from unittest.mock import MagicMock, patch

frappe = sys.modules.setdefault("frappe", MagicMock())
frappe._ = lambda value: value
frappe.ValidationError = ValueError
frappe.PermissionError = PermissionError
frappe.throw = lambda message, exc=Exception: (_ for _ in ()).throw(exc(message))

utils = ModuleType("frappe.utils")
utils.cint = lambda value: int(value or 0)
utils.flt = lambda value: float(value or 0)
utils.strip_html = lambda value: str(value or "").replace("<p>", "").replace("</p>", "")
utils.nowdate = lambda: "2026-08-24"
sys.modules.setdefault("frappe.utils", utils)

from moradi_custom.catalog.data import (
    PUBLIC_ITEM_FIELDS,
    _build_category_tree,
    _packaging,
    _public_item_dto,
    assert_public_payload_safe,
    available_quantity,
)
from moradi_custom.catalog.permissions import can_access_desk, is_salesperson
from moradi_custom.catalog.sales_invoice import _clean_selections


class TestCatalogData(unittest.TestCase):
    def test_available_stock_formula_excludes_both_reservations(self):
        self.assertEqual(available_quantity(100, 7, 3), 90)
        self.assertEqual(available_quantity(None, None, None), 0)

    def test_carton_packaging_is_derived_from_conversion(self):
        self.assertEqual(
            _packaging(
                "Stück",
                [
                    {"uom": "Stück", "conversion_factor": 1},
                    {"uom": "Karton", "conversion_factor": 12},
                ],
            ),
            "12 Stück/Karton",
        )
        self.assertEqual(_packaging("Stück", [{"uom": "Stück", "conversion_factor": 1}]), "Stück")

    def test_public_dto_is_an_explicit_allowlist(self):
        item = SimpleNamespace(
            item_code="100",
            item_name="Testprodukt",
            custom_item_name_fa="محصول آزمایشی",
            item_group="Backzutaten",
            brand=None,
            description="<p>Beschreibung</p>",
            stock_uom="Stück",
        )
        dto = _public_item_dto(
            item,
            conversions=[{"uom": "Stück", "conversion_factor": 1}],
            quantity=5,
            image=None,
            item_group_name="Backzutaten & Backmittel",
            item_group_name_fa="مواد اولیه",
            brand_name_fa="برند آزمایشی",
        )
        self.assertEqual(tuple(dto), PUBLIC_ITEM_FIELDS)
        self.assertEqual(dto["availability"], "in_stock")
        self.assertEqual(dto["item_name_fa"], "محصول آزمایشی")
        self.assertEqual(dto["item_group_name"], "Backzutaten & Backmittel")
        self.assertEqual(dto["item_group_name_fa"], "مواد اولیه")
        self.assertEqual(dto["brand_name_fa"], "برند آزمایشی")
        assert_public_payload_safe({"items": [dto]})

    def test_complete_category_tree_keeps_empty_groups_and_hierarchy(self):
        groups = [
            SimpleNamespace(name="All Item Groups", item_group_name="All Item Groups", parent_item_group=None, is_group=1, custom_item_group_name_fa=None),
            SimpleNamespace(name="Food", item_group_name="Lebensmittel", parent_item_group="All Item Groups", is_group=1, custom_item_group_name_fa="مواد غذایی"),
            SimpleNamespace(name="Rice", item_group_name="Reis", parent_item_group="Food", is_group=0, custom_item_group_name_fa="برنج"),
            SimpleNamespace(name="Empty", item_group_name="Leer", parent_item_group="Food", is_group=0, custom_item_group_name_fa=None),
        ]
        tree = _build_category_tree(groups, ["Rice"])
        self.assertEqual([node["name"] for node in tree], ["Food"])
        self.assertEqual([node["name"] for node in tree[0]["children"]], ["Rice", "Empty"])
        self.assertEqual(tree[0]["count"], 1)
        self.assertEqual(tree[0]["children"][0]["count"], 1)
        self.assertEqual(tree[0]["children"][1]["count"], 0)
        self.assertEqual(tree[0]["children"][0]["label_fa"], "برنج")
        self.assertEqual(tree[0]["label_de"], "Lebensmittel")

    def test_public_privacy_guard_rejects_every_numeric_stock_key(self):
        for key in (
            "actual_qty",
            "stock_qty",
            "available_qty",
            "reserved_qty",
            "reserved_stock",
            "projected_qty",
            "warehouses",
            "available_stock",
            "rate",
            "price_list_rate",
            "amount",
            "currency",
        ):
            with self.subTest(key=key), self.assertRaises(AssertionError):
                assert_public_payload_safe({"items": [{key: 1}]})


class TestCatalogSecurity(unittest.TestCase):
    def test_only_system_users_receive_desk_capability(self):
        frappe.session.user = "internal@example.test"
        frappe.db.get_value.return_value = "System User"
        self.assertTrue(can_access_desk())
        frappe.db.get_value.return_value = "Website User"
        self.assertFalse(can_access_desk())

    def test_website_user_is_never_a_salesperson(self):
        frappe.session.user = "portal@example.test"
        frappe.db.get_value.return_value = "Website User"
        self.assertFalse(is_salesperson())

    def test_capability_check_requires_all_three_permissions(self):
        frappe.session.user = "seller@example.test"
        frappe.db.get_value.return_value = "System User"
        with patch.object(frappe, "has_permission", side_effect=[True, True, False]):
            self.assertFalse(is_salesperson())
        with patch.object(frappe, "has_permission", return_value=True):
            self.assertTrue(is_salesperson())

    def test_client_price_and_warehouse_fields_are_ignored(self):
        clean = _clean_selections(
            [
                {
                    "item_code": "100",
                    "qty": 2,
                    "uom": "Stück",
                    "rate": 0.01,
                    "conversion_factor": 999,
                    "warehouse": "Unofficial Warehouse - MF",
                    "amount": 0.02,
                }
            ]
        )
        self.assertEqual(clean, [{"item_code": "100", "uom": "Stück", "qty": 2.0}])

    def test_zero_and_negative_quantities_are_rejected(self):
        for quantity in (0, -1, "nan"):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                _clean_selections([{"item_code": "100", "qty": quantity, "uom": "Stück"}])


if __name__ == "__main__":
    unittest.main()
