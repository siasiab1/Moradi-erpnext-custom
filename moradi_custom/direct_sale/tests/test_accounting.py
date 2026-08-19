from __future__ import annotations

import sys
import unittest
from contextlib import contextmanager
from copy import deepcopy
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

try:
    __import__("frappe")
except ModuleNotFoundError:
    sys.modules["frappe"] = MagicMock()

import moradi_custom.direct_sale.accounting as accounting


class DirectSaleValidationError(Exception):
    pass


class DeliveryNoteStub:
    def __init__(self, **values):
        defaults = {
            "name": "DN-DIRECT-1",
            "docstatus": 1,
            "custom_billing_mode": "Direct Sale",
            "custom_direct_sale_journal_entry": None,
            "per_billed": 0,
            "status": "To Bill",
            "company": "Moradi Food",
            "customer": "CUSTOMER-1",
            "posting_date": "2026-08-18",
            "taxes_and_charges": None,
            "taxes": [],
            "is_return": 0,
            "disable_rounded_total": 0,
            "base_grand_total": Decimal("123.456"),
            "base_rounded_total": Decimal("123.46"),
        }
        defaults.update(values)
        self.__dict__.update(defaults)
        self.status_updates = []

    def get(self, fieldname, default=None):
        return getattr(self, fieldname, default)

    def set(self, fieldname, value):
        setattr(self, fieldname, value)

    def set_status(self, *, update=False, update_modified=True):
        self.status_updates.append(
            {"update": update, "update_modified": update_modified}
        )
        if self.docstatus == 2:
            self.status = "Cancelled"
        elif self.docstatus == 1 and self.per_billed == 100:
            self.status = "Completed"
        elif self.docstatus == 1 and self.per_billed > 0:
            self.status = "Partially Billed"
        elif self.docstatus == 1:
            self.status = "To Bill"


class JournalEntryStub:
    def __init__(
        self,
        payload=None,
        *,
        name="JV-DIRECT-1",
        docstatus=0,
        cancel_error=None,
        submit_error=None,
        custom_direct_sale_delivery_note="DN-DIRECT-1",
        require_delivery_note_ignore=False,
        delete_guard=None,
    ):
        self.payload = payload or {}
        self.name = name
        self.docstatus = docstatus
        self.cancel_error = cancel_error
        self.submit_error = submit_error
        self.custom_direct_sale_delivery_note = custom_direct_sale_delivery_note
        self.require_delivery_note_ignore = require_delivery_note_ignore
        self.delete_guard = delete_guard
        self.flags = SimpleNamespace(ignore_permissions=False)
        self.inserted = False
        self.submitted = False
        self.cancelled = False
        self.deleted = False

    def get(self, fieldname, default=None):
        return getattr(self, fieldname, default)

    def insert(self):
        self.inserted = True
        return self

    def submit(self):
        if self.submit_error:
            raise self.submit_error
        self.submitted = True
        self.docstatus = 1
        return self

    def cancel(self):
        if self.cancel_error:
            raise self.cancel_error
        if self.require_delivery_note_ignore and "Delivery Note" not in getattr(
            self, "ignore_linked_doctypes", ()
        ):
            raise RuntimeError("Delivery Note backlink blocked cancellation")
        self.cancelled = True
        self.docstatus = 2
        return self

    def delete(self, *, ignore_permissions=False):
        if self.delete_guard:
            self.delete_guard()
        self.deleted = True
        self.delete_ignored_permissions = ignore_permissions


class TestDirectSaleAccounting(unittest.TestCase):
    def setUp(self):
        self.accounts = {
            accounting.RECEIVABLE_ACCOUNT_NAME: {
                "name": "1200 - Direct Sales Receivable - MF",
                "company": "Moradi Food",
                "is_group": 0,
                "account_type": "Receivable",
                "root_type": "Asset",
                "account_currency": "EUR",
            },
            accounting.REVENUE_ACCOUNT_NAME: {
                "name": "4090 - Direct Sales Revenue - MF",
                "company": "Moradi Food",
                "is_group": 0,
                "account_type": "Income Account",
                "root_type": "Income",
                "account_currency": "EUR",
            },
        }
        self.company = {
            "name": "Moradi Food",
            "default_currency": "EUR",
            "cost_center": "Main - MF",
        }

    @contextmanager
    def _environment(
        self,
        *,
        accounts=None,
        company=None,
        customer_exists=True,
        journal_rows=None,
        linked_row=None,
        journal_doc=None,
        created_journal_doc=None,
    ):
        account_rows = deepcopy(self.accounts if accounts is None else accounts)
        company_details = deepcopy(self.company if company is None else company)
        reverse_rows = list(journal_rows or [])
        created_docs = []

        def get_all(doctype, *, filters, fields, limit_page_length):
            self.assertEqual(limit_page_length, 0)
            if doctype == "Account":
                account = account_rows.get(filters["account_name"])
                return [account] if account else []
            if doctype == "Journal Entry":
                return reverse_rows
            raise AssertionError(f"Unexpected get_all doctype: {doctype}")

        def get_value(doctype, name, fields, *, as_dict):
            if doctype == "Company":
                return company_details
            if doctype == "Journal Entry":
                if created_docs and name == created_docs[0].name:
                    return {
                        "name": created_docs[0].name,
                        "docstatus": created_docs[0].docstatus,
                        "custom_direct_sale_delivery_note": "DN-DIRECT-1",
                    }
                return linked_row
            raise AssertionError(f"Unexpected get_value doctype: {doctype}")

        def get_doc(*args):
            if len(args) == 1 and isinstance(args[0], dict):
                created = created_journal_doc or JournalEntryStub()
                created.payload = args[0]
                created_docs.append(created)
                return created
            if args[:1] == ("Journal Entry",):
                if journal_doc is None:
                    raise AssertionError("Cancellation Journal Entry was not supplied")
                return journal_doc
            raise AssertionError(f"Unexpected get_doc arguments: {args}")

        def throw(message, *args, **kwargs):
            del args, kwargs
            raise DirectSaleValidationError(str(message))

        db_mock = MagicMock()
        db_mock.get_value.side_effect = get_value
        db_mock.exists.return_value = customer_exists

        with (
            patch.object(accounting, "_", side_effect=lambda message: message),
            patch.object(accounting.frappe, "throw", side_effect=throw),
            patch.object(accounting.frappe, "get_all", side_effect=get_all) as get_all_mock,
            patch.object(accounting.frappe, "get_doc", side_effect=get_doc) as get_doc_mock,
            patch.object(accounting.frappe, "db", db_mock),
        ):
            yield SimpleNamespace(
                created_docs=created_docs,
                get_all=get_all_mock,
                get_doc=get_doc_mock,
                get_value=db_mock.get_value,
                exists=db_mock.exists,
                set_value=db_mock.set_value,
            )

    def _create(self, doc=None, **environment_options):
        doc = doc or DeliveryNoteStub()
        with self._environment(**environment_options) as state:
            result = accounting.create_direct_sale_journal_entry(doc)
        return doc, state, result

    def test_official_delivery_note_does_not_create_journal_entry(self):
        doc = DeliveryNoteStub(custom_billing_mode="Official", taxes=[{"charge_type": "Actual"}])

        with self._environment() as state:
            result = accounting.create_direct_sale_journal_entry(doc)

        self.assertIsNone(result)
        self.assertEqual(doc.per_billed, 0)
        self.assertEqual(doc.status, "To Bill")
        self.assertEqual(doc.status_updates, [])
        state.get_doc.assert_not_called()
        state.get_all.assert_not_called()

    def test_direct_sale_creates_and_submits_one_journal_entry(self):
        _, state, result = self._create()

        self.assertEqual(result, "JV-DIRECT-1")
        self.assertEqual(len(state.created_docs), 1)
        self.assertTrue(state.created_docs[0].inserted)
        self.assertTrue(state.created_docs[0].submitted)
        self.assertEqual(state.created_docs[0].docstatus, 1)
        self.assertTrue(state.created_docs[0].flags.ignore_permissions)

    def test_journal_entry_debits_direct_sales_receivable(self):
        _, state, _ = self._create()

        debit = state.created_docs[0].payload["accounts"][0]
        self.assertEqual(debit["account"], "1200 - Direct Sales Receivable - MF")
        self.assertEqual(debit["debit_in_account_currency"], Decimal("123.46"))

    def test_receivable_row_uses_delivery_note_customer(self):
        _, state, _ = self._create()

        debit = state.created_docs[0].payload["accounts"][0]
        self.assertEqual(debit["party_type"], "Customer")
        self.assertEqual(debit["party"], "CUSTOMER-1")

    def test_journal_entry_credits_direct_sales_revenue_without_party(self):
        _, state, _ = self._create()

        credit = state.created_docs[0].payload["accounts"][1]
        self.assertEqual(credit["account"], "4090 - Direct Sales Revenue - MF")
        self.assertEqual(credit["credit_in_account_currency"], Decimal("123.46"))
        self.assertNotIn("party_type", credit)
        self.assertNotIn("party", credit)

    def test_amount_uses_effective_company_currency_rounded_total(self):
        _, state, _ = self._create()

        payload = state.created_docs[0].payload
        self.assertEqual(payload["accounts"][0]["debit_in_account_currency"], Decimal("123.46"))
        self.assertEqual(payload["accounts"][1]["credit_in_account_currency"], Decimal("123.46"))

    def test_amount_uses_base_grand_total_when_rounding_is_disabled(self):
        doc = DeliveryNoteStub(disable_rounded_total=1)

        _, state, _ = self._create(doc)

        amount = state.created_docs[0].payload["accounts"][0]["debit_in_account_currency"]
        self.assertEqual(amount, Decimal("123.456"))

    def test_delivery_note_link_points_to_created_journal_entry(self):
        doc, state, _ = self._create()

        self.assertEqual(doc.custom_direct_sale_journal_entry, "JV-DIRECT-1")
        state.set_value.assert_any_call(
            "Delivery Note",
            "DN-DIRECT-1",
            "custom_direct_sale_journal_entry",
            "JV-DIRECT-1",
            update_modified=False,
        )

    def test_journal_entry_link_points_to_delivery_note(self):
        _, state, _ = self._create()

        payload = state.created_docs[0].payload
        self.assertEqual(payload["custom_direct_sale_delivery_note"], "DN-DIRECT-1")
        self.assertEqual(payload["posting_date"], "2026-08-18")

    def test_repeated_handler_invocation_is_idempotent(self):
        doc = DeliveryNoteStub()

        with self._environment() as state:
            first = accounting.create_direct_sale_journal_entry(doc)
            second = accounting.create_direct_sale_journal_entry(doc)

        self.assertEqual(first, "JV-DIRECT-1")
        self.assertEqual(second, "JV-DIRECT-1")
        self.assertEqual(len(state.created_docs), 1)

    def test_existing_reverse_link_is_reused_and_delivery_note_link_is_synchronized(self):
        journal_row = {
            "name": "JV-DIRECT-EXISTING",
            "docstatus": 1,
            "custom_direct_sale_delivery_note": "DN-DIRECT-1",
        }
        doc = DeliveryNoteStub(custom_direct_sale_journal_entry=None)

        with self._environment(journal_rows=[journal_row]) as state:
            result = accounting.create_direct_sale_journal_entry(doc)

        self.assertEqual(result, journal_row["name"])
        self.assertEqual(doc.custom_direct_sale_journal_entry, journal_row["name"])
        state.get_doc.assert_not_called()

    def test_existing_delivery_note_link_synchronizes_missing_journal_entry_link(self):
        linked_row = {
            "name": "JV-DIRECT-EXISTING",
            "docstatus": 1,
            "custom_direct_sale_delivery_note": None,
        }
        doc = DeliveryNoteStub(custom_direct_sale_journal_entry=linked_row["name"])

        with self._environment(linked_row=linked_row) as state:
            result = accounting.create_direct_sale_journal_entry(doc)

        self.assertEqual(result, linked_row["name"])
        state.set_value.assert_any_call(
            "Journal Entry",
            linked_row["name"],
            "custom_direct_sale_delivery_note",
            "DN-DIRECT-1",
            update_modified=False,
        )
        state.get_doc.assert_not_called()

    def test_successful_accounting_marks_delivery_note_billing_complete(self):
        doc, state, _ = self._create()

        self.assertEqual(doc.per_billed, 100)
        self.assertEqual(doc.status, "Completed")
        self.assertEqual(
            doc.status_updates,
            [{"update": True, "update_modified": False}],
        )
        self.assertEqual(
            state.set_value.call_args_list[-1].args,
            ("Delivery Note", "DN-DIRECT-1", "per_billed", 100),
        )
        self.assertEqual(
            state.set_value.call_args_list[-1].kwargs,
            {"update_modified": False},
        )

    def test_billing_completion_happens_after_journal_entry_link(self):
        _, state, _ = self._create()

        fields = [call.args[2] for call in state.set_value.call_args_list]
        self.assertEqual(
            fields,
            ["custom_direct_sale_journal_entry", "per_billed"],
        )

    def test_failed_accounting_does_not_mark_delivery_note_billing_complete(self):
        accounts = deepcopy(self.accounts)
        del accounts[accounting.REVENUE_ACCOUNT_NAME]
        doc = DeliveryNoteStub()

        with self._environment(accounts=accounts) as state:
            with self.assertRaisesRegex(DirectSaleValidationError, "Direct Sales Revenue"):
                accounting.create_direct_sale_journal_entry(doc)

        self.assertEqual(doc.per_billed, 0)
        self.assertEqual(doc.status, "To Bill")
        self.assertEqual(doc.status_updates, [])
        self.assertFalse(
            any(call.args[2] == "per_billed" for call in state.set_value.call_args_list)
        )

    def test_failed_journal_entry_submit_does_not_mark_billing_complete(self):
        doc = DeliveryNoteStub()
        failed_journal_entry = JournalEntryStub(submit_error=RuntimeError("submit failed"))

        with self._environment(created_journal_doc=failed_journal_entry) as state:
            with self.assertRaisesRegex(RuntimeError, "submit failed"):
                accounting.create_direct_sale_journal_entry(doc)

        self.assertEqual(doc.per_billed, 0)
        self.assertEqual(doc.status, "To Bill")
        self.assertEqual(doc.status_updates, [])
        self.assertFalse(
            any(call.args[2] == "per_billed" for call in state.set_value.call_args_list)
        )

    def test_multiple_active_journal_entries_are_blocked(self):
        rows = [
            {
                "name": "JV-DIRECT-1",
                "docstatus": 1,
                "custom_direct_sale_delivery_note": "DN-DIRECT-1",
            },
            {
                "name": "JV-DIRECT-2",
                "docstatus": 0,
                "custom_direct_sale_delivery_note": "DN-DIRECT-1",
            },
        ]

        with self._environment(journal_rows=rows):
            with self.assertRaisesRegex(DirectSaleValidationError, "Multiple active"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

    def test_existing_draft_journal_entry_blocks_submission_without_creating_another(self):
        row = {
            "name": "JV-DIRECT-DRAFT",
            "docstatus": 0,
            "custom_direct_sale_delivery_note": "DN-DIRECT-1",
        }

        with self._environment(journal_rows=[row]) as state:
            with self.assertRaisesRegex(DirectSaleValidationError, "Draft Direct Sale"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

        state.get_doc.assert_not_called()

    def test_direct_sale_with_tax_rows_is_blocked(self):
        doc = DeliveryNoteStub(taxes=[{"charge_type": "On Net Total"}])

        with self._environment():
            with self.assertRaisesRegex(DirectSaleValidationError, accounting.TAX_ERROR):
                accounting.create_direct_sale_journal_entry(doc)

    def test_direct_sale_with_tax_template_is_blocked(self):
        doc = DeliveryNoteStub(taxes_and_charges="Germany VAT")

        with self._environment():
            with self.assertRaisesRegex(DirectSaleValidationError, accounting.TAX_ERROR):
                accounting.create_direct_sale_journal_entry(doc)

    def test_official_delivery_note_with_taxes_is_unaffected(self):
        doc = DeliveryNoteStub(
            custom_billing_mode="Official",
            taxes_and_charges="Germany VAT",
            taxes=[{"charge_type": "On Net Total"}],
        )

        with self._environment() as state:
            accounting.create_direct_sale_journal_entry(doc)

        state.get_doc.assert_not_called()
        state.get_all.assert_not_called()

    def test_missing_receivable_account_is_blocked(self):
        accounts = deepcopy(self.accounts)
        del accounts[accounting.RECEIVABLE_ACCOUNT_NAME]

        with self._environment(accounts=accounts):
            with self.assertRaisesRegex(DirectSaleValidationError, "Direct Sales Receivable"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

    def test_missing_revenue_account_is_blocked(self):
        accounts = deepcopy(self.accounts)
        del accounts[accounting.REVENUE_ACCOUNT_NAME]

        with self._environment(accounts=accounts):
            with self.assertRaisesRegex(DirectSaleValidationError, "Direct Sales Revenue"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

    def test_invalid_receivable_account_type_is_blocked(self):
        accounts = deepcopy(self.accounts)
        accounts[accounting.RECEIVABLE_ACCOUNT_NAME]["account_type"] = "Bank"

        with self._environment(accounts=accounts):
            with self.assertRaisesRegex(DirectSaleValidationError, "Account Type Receivable"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

    def test_invalid_revenue_root_type_is_blocked(self):
        accounts = deepcopy(self.accounts)
        accounts[accounting.REVENUE_ACCOUNT_NAME]["root_type"] = "Liability"

        with self._environment(accounts=accounts):
            with self.assertRaisesRegex(DirectSaleValidationError, "Root Type Income"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

    def test_group_account_is_blocked(self):
        accounts = deepcopy(self.accounts)
        accounts[accounting.REVENUE_ACCOUNT_NAME]["is_group"] = 1

        with self._environment(accounts=accounts):
            with self.assertRaisesRegex(DirectSaleValidationError, "non-group"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

    def test_account_in_non_company_currency_is_blocked(self):
        accounts = deepcopy(self.accounts)
        accounts[accounting.RECEIVABLE_ACCOUNT_NAME]["account_currency"] = "USD"

        with self._environment(accounts=accounts):
            with self.assertRaisesRegex(DirectSaleValidationError, "company currency EUR"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

    def test_missing_customer_is_blocked(self):
        with self._environment(customer_exists=False):
            with self.assertRaisesRegex(DirectSaleValidationError, "valid Customer"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

    def test_missing_company_is_blocked(self):
        with self._environment(company={}):
            with self.assertRaisesRegex(DirectSaleValidationError, "does not exist"):
                accounting.create_direct_sale_journal_entry(DeliveryNoteStub())

    def test_non_positive_amount_is_blocked(self):
        doc = DeliveryNoteStub(base_rounded_total=0, base_grand_total=0)

        with self._environment():
            with self.assertRaisesRegex(DirectSaleValidationError, "greater than zero"):
                accounting.create_direct_sale_journal_entry(doc)

    def test_cancel_submitted_direct_sale_cancels_journal_entry(self):
        journal_doc = JournalEntryStub(
            name="JV-DIRECT-EXISTING",
            docstatus=1,
            require_delivery_note_ignore=True,
        )
        linked_row = {
            "name": journal_doc.name,
            "docstatus": 1,
            "custom_direct_sale_delivery_note": "DN-DIRECT-1",
        }
        doc = DeliveryNoteStub(custom_direct_sale_journal_entry=journal_doc.name)

        with self._environment(linked_row=linked_row, journal_doc=journal_doc) as state:
            accounting.cancel_direct_sale_journal_entry(doc)

        self.assertTrue(journal_doc.cancelled)
        self.assertEqual(journal_doc.docstatus, 2)
        self.assertTrue(journal_doc.flags.ignore_permissions)
        self.assertEqual(journal_doc.ignore_linked_doctypes, ("Delivery Note",))
        self.assertEqual(doc.custom_direct_sale_journal_entry, journal_doc.name)
        self.assertEqual(journal_doc.custom_direct_sale_delivery_note, doc.name)
        self.assertEqual(state.created_docs, [])
        state.set_value.assert_not_called()

    def test_inconsistent_journal_entry_reverse_link_blocks_cancellation(self):
        journal_doc = JournalEntryStub(
            name="JV-DIRECT-WRONG-LINK",
            docstatus=1,
            custom_direct_sale_delivery_note="DN-OTHER",
        )
        linked_row = {
            "name": journal_doc.name,
            "docstatus": 1,
            "custom_direct_sale_delivery_note": "DN-DIRECT-1",
        }
        doc = DeliveryNoteStub(custom_direct_sale_journal_entry=journal_doc.name)

        with self._environment(linked_row=linked_row, journal_doc=journal_doc):
            with self.assertRaisesRegex(
                DirectSaleValidationError,
                "is not linked to Delivery Note DN-DIRECT-1",
            ):
                accounting.cancel_direct_sale_journal_entry(doc)

        self.assertFalse(journal_doc.cancelled)
        self.assertFalse(hasattr(journal_doc, "ignore_linked_doctypes"))

    def test_already_cancelled_journal_entry_allows_delivery_note_cancellation(self):
        linked_row = {
            "name": "JV-DIRECT-CANCELLED",
            "docstatus": 2,
            "custom_direct_sale_delivery_note": "DN-DIRECT-1",
        }
        doc = DeliveryNoteStub(custom_direct_sale_journal_entry=linked_row["name"])

        with self._environment(linked_row=linked_row) as state:
            accounting.cancel_direct_sale_journal_entry(doc)

        state.get_doc.assert_not_called()

    def test_missing_linked_journal_entry_allows_delivery_note_cancellation(self):
        doc = DeliveryNoteStub(custom_direct_sale_journal_entry=None)

        with self._environment() as state:
            accounting.cancel_direct_sale_journal_entry(doc)

        state.get_doc.assert_not_called()

    def test_cancellation_finds_journal_entry_by_reverse_link(self):
        journal_doc = JournalEntryStub(name="JV-DIRECT-REVERSE", docstatus=1)
        journal_row = {
            "name": journal_doc.name,
            "docstatus": 1,
            "custom_direct_sale_delivery_note": "DN-DIRECT-1",
        }
        doc = DeliveryNoteStub(custom_direct_sale_journal_entry=None)

        with self._environment(journal_rows=[journal_row], journal_doc=journal_doc):
            accounting.cancel_direct_sale_journal_entry(doc)

        self.assertTrue(journal_doc.cancelled)

    def test_journal_entry_cancel_failure_blocks_delivery_note_cancellation(self):
        journal_doc = JournalEntryStub(
            name="JV-DIRECT-EXISTING",
            docstatus=1,
            cancel_error=RuntimeError("linked accounting document"),
        )
        linked_row = {
            "name": journal_doc.name,
            "docstatus": 1,
            "custom_direct_sale_delivery_note": "DN-DIRECT-1",
        }
        doc = DeliveryNoteStub(custom_direct_sale_journal_entry=journal_doc.name)

        with self._environment(linked_row=linked_row, journal_doc=journal_doc):
            with self.assertRaisesRegex(DirectSaleValidationError, "Unable to cancel"):
                accounting.cancel_direct_sale_journal_entry(doc)

        self.assertEqual(journal_doc.ignore_linked_doctypes, ("Delivery Note",))
        self.assertFalse(journal_doc.cancelled)

    def test_draft_journal_entry_is_deleted_during_cancellation(self):
        doc = DeliveryNoteStub(custom_direct_sale_journal_entry="JV-DIRECT-DRAFT")
        journal_doc = JournalEntryStub(
            name=doc.custom_direct_sale_journal_entry,
            docstatus=0,
            delete_guard=lambda: self.assertIsNone(doc.custom_direct_sale_journal_entry),
        )
        linked_row = {
            "name": journal_doc.name,
            "docstatus": 0,
            "custom_direct_sale_delivery_note": "DN-DIRECT-1",
        }
        with self._environment(linked_row=linked_row, journal_doc=journal_doc):
            accounting.cancel_direct_sale_journal_entry(doc)

        self.assertTrue(journal_doc.deleted)
        self.assertTrue(journal_doc.delete_ignored_permissions)
        self.assertIsNone(doc.custom_direct_sale_journal_entry)
        self.assertFalse(hasattr(journal_doc, "ignore_linked_doctypes"))

    def test_official_delivery_note_cancellation_is_unaffected(self):
        doc = DeliveryNoteStub(custom_billing_mode="Official")

        with self._environment() as state:
            accounting.cancel_direct_sale_journal_entry(doc)

        state.get_all.assert_not_called()
        state.get_doc.assert_not_called()

    def test_direct_sale_return_is_explicitly_blocked(self):
        doc = DeliveryNoteStub(is_return=1, base_rounded_total=Decimal("-123.46"))

        with self._environment():
            with self.assertRaisesRegex(DirectSaleValidationError, accounting.RETURN_ERROR):
                accounting.create_direct_sale_journal_entry(doc)


if __name__ == "__main__":
    unittest.main()
