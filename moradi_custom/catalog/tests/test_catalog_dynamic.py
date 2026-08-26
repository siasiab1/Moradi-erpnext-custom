from __future__ import annotations

import unittest
import uuid

import frappe
from frappe.model.rename_doc import rename_doc
from frappe.tests import IntegrationTestCase

from moradi_custom.catalog.api import get_public_catalog, search_customers


class TestCatalogDynamicMasterData(IntegrationTestCase):
    def setUp(self):
        super().setUp()
        frappe.set_user("Administrator")

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    @staticmethod
    def _flatten(nodes):
        flattened = []
        for node in nodes:
            flattened.append(node)
            flattened.extend(TestCatalogDynamicMasterData._flatten(node.get("children") or []))
        return flattened

    @staticmethod
    def _delete(doctype: str, name: str) -> None:
        if frappe.db.exists(doctype, name):
            frappe.delete_doc(doctype, name)

    def test_item_group_create_rename_persian_reparent_and_delete_is_live(self):
        marker = uuid.uuid4().hex[:10]
        parent = f"ZZ QA Parent {marker}"
        renamed = f"ZZ QA Parent Renamed {marker}"
        child = f"ZZ QA Child {marker}"
        label_fa = f"دسته آزمایشی {marker}"
        try:
            frappe.get_doc(
                {
                    "doctype": "Item Group",
                    "item_group_name": parent,
                    "parent_item_group": "All Item Groups",
                    "is_group": 1,
                }
            ).insert()
            roots = get_public_catalog()["filters"]["item_groups"]
            self.assertIn(parent, [node["name"] for node in roots])

            rename_doc("Item Group", parent, renamed)
            roots = get_public_catalog()["filters"]["item_groups"]
            self.assertIn(renamed, [node["name"] for node in roots])
            self.assertNotIn(parent, [node["name"] for node in roots])

            frappe.get_doc(
                {
                    "doctype": "Item Group",
                    "item_group_name": child,
                    "parent_item_group": renamed,
                    "is_group": 0,
                    "custom_item_group_name_fa": label_fa,
                }
            ).insert()
            nodes = self._flatten(get_public_catalog()["filters"]["item_groups"])
            selected = next(node for node in nodes if node["name"] == child)
            self.assertEqual(selected["parent"], renamed)
            self.assertEqual(selected["label_fa"], label_fa)

            child_doc = frappe.get_doc("Item Group", child)
            child_doc.parent_item_group = "All Item Groups"
            child_doc.save()
            roots = get_public_catalog()["filters"]["item_groups"]
            selected = next(node for node in roots if node["name"] == child)
            self.assertIsNone(selected["parent"])

            self._delete("Item Group", child)
            self._delete("Item Group", renamed)
            names = {node["name"] for node in self._flatten(get_public_catalog()["filters"]["item_groups"])}
            self.assertTrue({parent, renamed, child}.isdisjoint(names))
        finally:
            self._delete("Item Group", child)
            self._delete("Item Group", renamed)
            self._delete("Item Group", parent)

    def test_item_create_search_uom_image_move_disable_and_delete_is_live(self):
        marker = uuid.uuid4().hex[:10]
        group_a = f"ZZ QA Product A {marker}"
        group_b = f"ZZ QA Product B {marker}"
        item_code = f"ZZ-QA-ITEM-{marker}"
        item_name = f"ZZ QA Live Product {marker}"
        item_name_fa = f"محصول آزمایشی {marker}"
        stock_uom = frappe.db.get_value("Item", {"stock_uom": ["is", "set"]}, "stock_uom")
        if not stock_uom:
            raise unittest.SkipTest("Pilot has no configured stock UOM")
        alternative_uoms = frappe.get_all(
            "UOM", filters={"name": ["!=", stock_uom]}, pluck="name", limit=1
        )
        try:
            for group in (group_a, group_b):
                frappe.get_doc(
                    {
                        "doctype": "Item Group",
                        "item_group_name": group,
                        "parent_item_group": "All Item Groups",
                        "is_group": 0,
                    }
                ).insert()
            item = frappe.get_doc(
                {
                    "doctype": "Item",
                    "item_code": item_code,
                    "item_name": item_name,
                    "custom_item_name_fa": item_name_fa,
                    "item_group": group_a,
                    "stock_uom": stock_uom,
                    "is_stock_item": 0,
                    "is_sales_item": 1,
                    "disabled": 0,
                    "image": "/assets/moradi_custom/images/moradi-logo.jpg",
                }
            )
            if alternative_uoms:
                item.append("uoms", {"uom": alternative_uoms[0], "conversion_factor": 2})
            item.insert()

            for term in (item_code, item_name, item_name_fa):
                payload = get_public_catalog(search=term, page_size=48)
                self.assertIn(item_code, {row["item_code"] for row in payload["items"]})
            payload = get_public_catalog(item_group=group_a, page_size=48)
            selected = next(row for row in payload["items"] if row["item_code"] == item_code)
            self.assertEqual(selected["item_group"], group_a)
            self.assertEqual(selected["image"], "/assets/moradi_custom/images/moradi-logo.jpg")
            self.assertIn(stock_uom, {row["uom"] for row in selected["uoms"]})
            if alternative_uoms:
                self.assertIn(alternative_uoms[0], {row["uom"] for row in selected["uoms"]})
                self.assertIn(
                    alternative_uoms[0],
                    {row["uom"] for row in payload["filters"]["packaging"]},
                )

            frappe.db.set_value("Item", item_code, "item_group", group_b)
            self.assertNotIn(
                item_code,
                {row["item_code"] for row in get_public_catalog(item_group=group_a, page_size=48)["items"]},
            )
            self.assertIn(
                item_code,
                {row["item_code"] for row in get_public_catalog(item_group=group_b, page_size=48)["items"]},
            )

            frappe.db.set_value("Item", item_code, "disabled", 1)
            self.assertNotIn(
                item_code,
                {row["item_code"] for row in get_public_catalog(search=item_code, page_size=48)["items"]},
            )
            self._delete("Item", item_code)
            self._delete("Item Group", group_b)
            self._delete("Item Group", group_a)
            self.assertFalse(frappe.db.exists("Item", item_code))
        finally:
            self._delete("Item", item_code)
            self._delete("Item Group", group_b)
            self._delete("Item Group", group_a)

    def test_customer_create_number_change_search_and_delete_is_live(self):
        if not frappe.conf.get("server_script_enabled"):
            raise unittest.SkipTest(
                "Pilot Customer creation is blocked because an enabled Customer Server Script exists while Server Scripts are disabled"
            )
        marker = uuid.uuid4().hex[:10]
        customer_name = f"ZZ QA Customer {marker}"
        number_a = f"ZZ-{marker}-A"
        number_b = f"ZZ-{marker}-B"
        customer_id = None
        try:
            customer = frappe.get_doc(
                {
                    "doctype": "Customer",
                    "customer_name": customer_name,
                    "customer_type": "Individual",
                    "custom_customer_number": number_a,
                }
            ).insert()
            customer_id = customer.name
            selected = next(row for row in search_customers(number_a) if row["name"] == customer.name)
            self.assertEqual(selected["customer_number"], number_a)

            frappe.db.set_value("Customer", customer.name, "custom_customer_number", number_b)
            selected = next(row for row in search_customers(number_b) if row["name"] == customer.name)
            self.assertEqual(selected["customer_number"], number_b)

            self._delete("Customer", customer.name)
            self.assertFalse(any(row["name"] == customer.name for row in search_customers(number_b)))
        finally:
            if customer_id:
                self._delete("Customer", customer_id)


if __name__ == "__main__":
    unittest.main()
