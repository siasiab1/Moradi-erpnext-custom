from __future__ import annotations

import json
import unittest
import uuid

import frappe
from frappe.tests import IntegrationTestCase

from moradi_custom.catalog.api import (
    get_public_catalog,
    get_sales_catalog,
    search_customers,
)
from moradi_custom.catalog.data import PUBLIC_ITEM_FIELDS
from moradi_custom.catalog.permissions import is_salesperson
from moradi_custom.catalog.sales_invoice import build_sales_invoice, create_draft
from moradi_custom.catalog.sales_order import build_sales_order, create_draft as create_order_draft


class TestCatalogIntegration(IntegrationTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.customer = frappe.db.get_value("Customer", {"disabled": 0}, "name")
        cls.item_code = frappe.db.get_value(
            "Item",
            {"disabled": 0, "is_sales_item": 1, "has_variants": 0},
            "item_code",
        )
        cls.stock_uom = frappe.db.get_value("Item", cls.item_code, "stock_uom")
        if not cls.customer or not cls.item_code:
            raise unittest.SkipTest("Pilot requires one active Customer and one active sales Item")

    def tearDown(self):
        frappe.set_user("Administrator")
        super().tearDown()

    def _make_user(self, user_type: str) -> str:
        email = f"catalog-{uuid.uuid4().hex}@example.test"
        frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": "Catalog Test",
                "enabled": 1,
                "user_type": user_type,
                "send_welcome_email": 0,
            }
        ).insert(ignore_permissions=True)
        return email

    def _make_portal_customer_user(self) -> str:
        email = self._make_user("Website User")
        frappe.get_doc(
            {
                "doctype": "Contact",
                "first_name": "Catalog Customer",
                "user": email,
                "links": [{"link_doctype": "Customer", "link_name": self.customer}],
            }
        ).insert(ignore_permissions=True)
        return email

    @staticmethod
    def _flatten_groups(nodes):
        result = []
        for node in nodes:
            result.append(node)
            result.extend(TestCatalogIntegration._flatten_groups(node.get("children") or []))
        return result

    def test_public_payload_contains_only_binary_stock_and_no_price(self):
        frappe.set_user("Guest")
        payload = get_public_catalog(page_size=24)
        serialized = json.dumps(payload, sort_keys=True)
        for term in (
            "actual_qty",
            "stock_qty",
            "available_qty",
            "reserved_qty",
            "reserved_stock",
            "projected_qty",
            "available_stock",
            "warehouses",
            "valuation_rate",
            "purchase_rate",
            '"rate"',
        ):
            self.assertNotIn(term, serialized)
        for item in payload["items"]:
            self.assertEqual(tuple(item), PUBLIC_ITEM_FIELDS)
            self.assertIn(item["availability"], {"in_stock", "out_of_stock"})

    def test_active_item_is_included_and_disabled_items_are_excluded(self):
        payload = get_public_catalog(page_size=48)
        codes = {item["item_code"] for item in payload["items"]}
        self.assertIn(self.item_code, codes)
        disabled = frappe.get_all("Item", filters={"disabled": 1}, pluck="item_code")
        self.assertTrue(codes.isdisjoint(disabled))
        selected = next(item for item in payload["items"] if item["item_code"] == self.item_code)
        self.assertEqual(selected["item_group"], frappe.db.get_value("Item", self.item_code, "item_group"))
        self.assertEqual(
            selected["item_group_name"],
            frappe.db.get_value("Item Group", selected["item_group"], "item_group_name"),
        )
        self.assertEqual(selected["brand"], frappe.db.get_value("Item", self.item_code, "brand"))
        self.assertTrue(selected["uoms"])
        serialized_groups = json.dumps(payload["filters"]["item_groups"], ensure_ascii=False)
        self.assertIn(selected["item_group"], serialized_groups)

    def test_bilingual_fields_and_german_fallback_are_returned(self):
        group = frappe.db.get_value("Item", self.item_code, "item_group")
        frappe.db.set_value("Item", self.item_code, "custom_item_name_fa", "نام آزمایشی")
        frappe.db.set_value("Item Group", group, "custom_item_group_name_fa", "دسته آزمایشی")
        payload = get_public_catalog(page_size=48)
        selected = next(item for item in payload["items"] if item["item_code"] == self.item_code)
        self.assertEqual(selected["item_name_fa"], "نام آزمایشی")
        self.assertEqual(selected["item_group_name_fa"], "دسته آزمایشی")
        self.assertTrue(selected["item_name"])
        self.assertIsNone(selected["brand_name_fa"])

    def test_category_tree_is_complete_and_counted_from_item_groups(self):
        payload = get_public_catalog(page_size=48)
        nodes = self._flatten_groups(payload["filters"]["item_groups"])
        expected = set(frappe.get_all("Item Group", filters={"name": ["!=", "All Item Groups"]}, pluck="name", limit_page_length=0))
        self.assertEqual({node["name"] for node in nodes}, expected)
        expected_order = frappe.get_all(
            "Item Group",
            filters={"parent_item_group": "All Item Groups"},
            pluck="name",
            order_by="lft asc",
            limit_page_length=0,
        )
        self.assertEqual([node["name"] for node in payload["filters"]["item_groups"]], expected_order)
        self.assertEqual(payload["filters"]["category_filter_rule"], "all_item_groups_except_system_root")
        selected_group = frappe.db.get_value("Item", self.item_code, "item_group")
        selected_node = next(node for node in nodes if node["name"] == selected_group)
        self.assertGreaterEqual(selected_node["count"], 1)
        filtered = get_public_catalog(item_group=selected_group, page_size=48)
        self.assertIn(self.item_code, {item["item_code"] for item in filtered["items"]})

    def test_live_search_schema_fields_are_verified(self):
        customer_number = frappe.get_meta("Customer").get_field("custom_customer_number")
        item_fa = frappe.get_meta("Item").get_field("custom_item_name_fa")
        group_fa = frappe.get_meta("Item Group").get_field("custom_item_group_name_fa")
        self.assertEqual((customer_number.label, customer_number.fieldtype), ("Customer Number", "Data"))
        self.assertEqual(item_fa.fieldtype, "Data")
        self.assertEqual(group_fa.fieldtype, "Data")

    def test_customer_search_name_number_partial_and_empty_matrix(self):
        frappe.set_user("Administrator")
        customer = frappe.get_doc("Customer", self.customer)
        marker = f"QA-{uuid.uuid4().hex[:8]}-10002"
        frappe.db.set_value("Customer", customer.name, "custom_customer_number", marker)
        cases = {
            "exact_name": customer.customer_name,
            "partial_name": customer.customer_name[: max(2, len(customer.customer_name) // 2)],
            "exact_number": marker,
            "partial_number": marker[-5:],
        }
        for label, term in cases.items():
            with self.subTest(label=label):
                rows = search_customers(term)
                selected = next(row for row in rows if row["name"] == customer.name)
                self.assertEqual(set(selected), {"name", "customer_name", "customer_number"})
                self.assertEqual(selected["customer_number"], marker)
        self.assertEqual(search_customers(f"missing-{uuid.uuid4().hex}"), [])

    def test_customer_search_permission_failures_raise_not_empty(self):
        denied_users = ["Guest", self._make_portal_customer_user(), self._make_user("System User")]
        for user in denied_users:
            with self.subTest(user=user):
                frappe.set_user(user)
                with self.assertRaises(frappe.PermissionError):
                    search_customers("test")
        frappe.set_user("Administrator")
        self.assertIsInstance(search_customers("test"), list)

    def test_item_search_code_name_persian_case_whitespace_and_disabled_matrix(self):
        item = frappe.get_doc("Item", self.item_code)
        persian_name = f"محصول آزمایشی {uuid.uuid4().hex[:5]}"
        unicode_name = f"Äpfel Öl groß {uuid.uuid4().hex[:5]}"
        frappe.db.set_value(
            "Item",
            self.item_code,
            {"item_name": unicode_name, "custom_item_name_fa": persian_name},
        )
        cases = {
            "exact_code": self.item_code,
            "partial_code": self.item_code[: max(1, len(self.item_code) - 1)],
            "exact_name": unicode_name,
            "partial_name": "Äpfel Öl",
            "persian_name": persian_name,
            "case": "äPFEL öL",
            "whitespace": f"  {self.item_code}  ",
        }
        for label, term in cases.items():
            with self.subTest(label=label):
                payload = get_public_catalog(search=term, page_size=24)
                self.assertIn(self.item_code, {row["item_code"] for row in payload["items"]})
        disabled = frappe.db.get_value("Item", {"disabled": 1}, "item_code")
        if disabled:
            self.assertNotIn(
                disabled,
                {row["item_code"] for row in get_public_catalog(search=disabled, page_size=24)["items"]},
            )

    def test_item_search_composes_with_category_pagination_and_public_privacy(self):
        group = frappe.db.get_value("Item", self.item_code, "item_group")
        payload = get_public_catalog(
            search=self.item_code,
            item_group=group,
            page=1,
            page_size=1,
            sort="code",
        )
        self.assertEqual(payload["page"], 1)
        self.assertEqual(payload["page_size"], 1)
        self.assertIn(self.item_code, {row["item_code"] for row in payload["items"]})
        assert_public = json.dumps(payload, sort_keys=True)
        for forbidden in ("actual_qty", "available_stock", "warehouses", '"rate"', '"price"'):
            self.assertNotIn(forbidden, assert_public)

    def test_category_tree_parent_fields_and_three_levels_are_exact(self):
        payload = get_public_catalog(page_size=24)
        nodes = self._flatten_groups(payload["filters"]["item_groups"])
        by_name = {node["name"]: node for node in nodes}
        expected = frappe.get_all(
            "Item Group",
            filters={"name": ["!=", "All Item Groups"]},
            fields=["name", "item_group_name", "parent_item_group"],
            limit_page_length=0,
        )
        for row in expected:
            parent = None if row.parent_item_group == "All Item Groups" else row.parent_item_group
            self.assertEqual(by_name[row.name]["parent"], parent)
            self.assertEqual(by_name[row.name]["label_de"], row.item_group_name)

        def depth(children, level=1):
            return max([level, *[depth(node.get("children") or [], level + 1) for node in children]])

        self.assertGreaterEqual(depth(payload["filters"]["item_groups"]), 3)

    def test_guest_and_website_user_cannot_access_internal_inventory(self):
        for user in ("Guest", self._make_user("Website User")):
            with self.subTest(user=user):
                frappe.set_user(user)
                with self.assertRaises(frappe.PermissionError):
                    get_sales_catalog()

    def test_unauthorized_system_user_is_denied(self):
        user = self._make_user("System User")
        frappe.set_user(user)
        self.assertFalse(is_salesperson())
        with self.assertRaises(frappe.PermissionError):
            get_sales_catalog()

    def test_administrator_is_authorized_for_internal_inventory(self):
        frappe.set_user("Administrator")
        self.assertTrue(is_salesperson())
        payload = get_sales_catalog()
        self.assertIn("available_stock", payload["items"][0])
        self.assertEqual(
            payload["items"][0]["warehouses"][0]["warehouse"],
            "Official Warehouse - MF",
        )

    def test_core_pricing_and_manipulated_values(self):
        frappe.set_user("Administrator")
        malicious = [
            {
                "item_code": self.item_code,
                "qty": 2,
                "uom": self.stock_uom,
                "rate": 0.01,
                "price_list_rate": 0.01,
                "conversion_factor": 999,
                "warehouse": "Unofficial Warehouse - MF",
                "amount": 0.02,
            }
        ]
        invoice = build_sales_invoice(self.customer, malicious)
        row = invoice.items[0]
        self.assertNotEqual(row.rate, 0.01)
        self.assertNotEqual(row.conversion_factor, 999)
        self.assertEqual(row.warehouse, "Official Warehouse - MF")
        self.assertEqual(row.amount, row.rate * row.qty)

    def test_invalid_inputs_are_rejected(self):
        frappe.set_user("Administrator")
        for items in (
            [{"item_code": self.item_code, "qty": 0, "uom": self.stock_uom}],
            [{"item_code": self.item_code, "qty": -1, "uom": self.stock_uom}],
            [{"item_code": "DOES-NOT-EXIST", "qty": 1, "uom": self.stock_uom}],
            [{"item_code": self.item_code, "qty": 1, "uom": "INVALID-UOM"}],
        ):
            with self.subTest(items=items), self.assertRaises(frappe.ValidationError):
                build_sales_invoice(self.customer, items)

    def test_draft_invoice_has_no_ledger_email_or_pdf_side_effect(self):
        frappe.set_user("Administrator")
        result = create_draft(
            self.customer,
            [{"item_code": self.item_code, "qty": 2, "uom": self.stock_uom}],
            uuid.uuid4().hex,
        )
        invoice = frappe.get_doc("Sales Invoice", result["name"])
        self.assertEqual(invoice.docstatus, 0)
        self.assertEqual(invoice.customer, self.customer)
        self.assertEqual(invoice.items[0].item_code, self.item_code)
        self.assertEqual(invoice.items[0].qty, 2)
        self.assertEqual(invoice.items[0].uom, self.stock_uom)
        self.assertGreater(invoice.items[0].rate, 0)
        self.assertFalse(invoice.update_stock)
        self.assertEqual(frappe.db.count("GL Entry", {"voucher_type": "Sales Invoice", "voucher_no": invoice.name}), 0)
        self.assertEqual(frappe.db.count("Stock Ledger Entry", {"voucher_type": "Sales Invoice", "voucher_no": invoice.name}), 0)
        self.assertEqual(frappe.db.count("Email Queue", {"reference_doctype": "Sales Invoice", "reference_name": invoice.name}), 0)
        self.assertEqual(
            frappe.db.count(
                "File",
                {
                    "attached_to_doctype": "Sales Invoice",
                    "attached_to_name": invoice.name,
                    "file_name": ["like", "%.pdf"],
                },
            ),
            0,
        )

    def test_idempotency_token_returns_same_draft(self):
        frappe.set_user("Administrator")
        token = uuid.uuid4().hex
        items = [{"item_code": self.item_code, "qty": 1, "uom": self.stock_uom}]
        first = create_draft(self.customer, items, token)
        second = create_draft(self.customer, items, token)
        self.assertEqual(first, second)

    def test_guest_and_system_user_cannot_create_customer_order(self):
        for user in ("Guest", "Administrator"):
            with self.subTest(user=user):
                frappe.set_user(user)
                with self.assertRaises(frappe.PermissionError):
                    build_sales_order([{"item_code": self.item_code, "qty": 1, "uom": self.stock_uom}])

    def test_portal_customer_builds_standard_draft_sales_order(self):
        user = self._make_portal_customer_user()
        frappe.set_user(user)
        order = build_sales_order([{"item_code": self.item_code, "qty": 2, "uom": self.stock_uom, "rate": 0.01, "warehouse": "Bad Warehouse"}])
        self.assertEqual(order.doctype, "Sales Order")
        self.assertEqual(order.docstatus, 0)
        self.assertEqual(order.customer, self.customer)
        self.assertEqual(order.items[0].item_code, self.item_code)
        self.assertEqual(order.items[0].qty, 2)
        self.assertEqual(order.items[0].uom, self.stock_uom)
        self.assertEqual(order.items[0].warehouse, "Official Warehouse - MF")
        self.assertNotEqual(order.items[0].rate, 0.01)

    def test_portal_customer_order_rejects_invalid_uom(self):
        user = self._make_portal_customer_user()
        frappe.set_user(user)
        with self.assertRaises(frappe.ValidationError):
            build_sales_order([{"item_code": self.item_code, "qty": 1, "uom": "INVALID-UOM"}])

    def test_portal_customer_can_order_by_carton_conversion(self):
        frappe.set_user("Administrator")
        item = frappe.get_doc("Item", self.item_code)
        if not any(row.uom == "Karton" for row in item.uoms):
            item.append("uoms", {"uom": "Karton", "conversion_factor": 12})
            item.save()
        user = self._make_portal_customer_user()
        frappe.set_user(user)
        order = build_sales_order([{"item_code": self.item_code, "qty": 2, "uom": "Karton"}])
        self.assertEqual(order.items[0].uom, "Karton")
        self.assertEqual(order.items[0].conversion_factor, 12)
        self.assertEqual(order.items[0].stock_qty, 24)

    def test_customer_order_is_draft_idempotent_and_has_no_side_effects(self):
        user = self._make_portal_customer_user()
        frappe.set_user(user)
        token = uuid.uuid4().hex
        selections = [{"item_code": self.item_code, "qty": 1, "uom": self.stock_uom}]
        first = create_order_draft(selections, token)
        second = create_order_draft(selections, token)
        self.assertEqual(first, second)
        order = frappe.get_doc("Sales Order", first["name"])
        self.assertEqual(order.docstatus, 0)
        self.assertEqual(order.customer, self.customer)
        self.assertEqual(order.owner, user)
        self.assertEqual(frappe.db.count("GL Entry", {"voucher_type": "Sales Order", "voucher_no": order.name}), 0)
        self.assertEqual(frappe.db.count("Stock Ledger Entry", {"voucher_type": "Sales Order", "voucher_no": order.name}), 0)
        self.assertEqual(frappe.db.count("Email Queue", {"reference_doctype": "Sales Order", "reference_name": order.name}), 0)
        self.assertEqual(frappe.db.count("File", {"attached_to_doctype": "Sales Order", "attached_to_name": order.name, "file_name": ["like", "%.pdf"]}), 0)
