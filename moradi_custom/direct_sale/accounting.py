from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from typing import TYPE_CHECKING

import frappe
from frappe import _

from moradi_custom.direct_sale.delivery_note import DIRECT_SALE

if TYPE_CHECKING:
    from frappe.model.document import Document

RECEIVABLE_ACCOUNT_NAME = "Direct Sales Receivable"
REVENUE_ACCOUNT_NAME = "Direct Sales Revenue"
TAX_ERROR = "Direct Sale automatic accounting currently requires a Delivery Note without tax rows."
RETURN_ERROR = "Direct Sale returns are not supported yet."


@dataclass(frozen=True)
class DirectSaleAccountingSetup:
    company_currency: str
    cost_center: str | None
    receivable_account: str
    revenue_account: str


def _delivery_note_amount(doc: "Document") -> Decimal:
    # ERPNext uses the rounded company-currency total as the effective payable
    # total when rounding is enabled. Both company totals already include row
    # discounts and the document-level additional discount.
    if doc.get("disable_rounded_total"):
        raw_amount = doc.get("base_grand_total")
    else:
        raw_amount = doc.get("base_rounded_total") or doc.get("base_grand_total")

    try:
        amount = Decimal(str(raw_amount or 0))
    except (InvalidOperation, ValueError):
        amount = Decimal(0)

    if amount <= 0:
        frappe.throw(_("Direct Sale Delivery Note amount must be greater than zero."))
    return amount


def _validate_direct_sale_document(doc: "Document") -> None:
    if doc.get("docstatus") != 1:
        frappe.throw(_("Direct Sale accounting requires a submitted Delivery Note."))
    if doc.get("is_return"):
        frappe.throw(_(RETURN_ERROR))
    if doc.get("taxes_and_charges") or doc.get("taxes", []):
        frappe.throw(_(TAX_ERROR))
    if not doc.get("customer") or not frappe.db.exists("Customer", doc.customer):
        frappe.throw(_("A valid Customer is required for Direct Sale automatic accounting."))
    if not doc.get("company"):
        frappe.throw(_("Company is required for Direct Sale automatic accounting."))


def _resolve_account(
    account_name: str,
    company: str,
    company_currency: str,
    *,
    account_type: str | None = None,
    root_type: str | None = None,
) -> str:
    matches = frappe.get_all(
        "Account",
        filters={"account_name": account_name, "company": company},
        fields=["name", "company", "is_group", "account_type", "root_type", "account_currency"],
        limit_page_length=0,
    )
    if len(matches) != 1:
        frappe.throw(
            _("Exactly one account named {0} is required for company {1}.").format(account_name, company)
        )

    account = matches[0]
    if account.get("company") != company:
        frappe.throw(_("Account {0} must belong to company {1}.").format(account_name, company))
    if account.get("is_group"):
        frappe.throw(_("Account {0} must be a non-group account.").format(account_name))
    if account_type and account.get("account_type") != account_type:
        frappe.throw(
            _("Account {0} must have Account Type {1}.").format(account_name, account_type)
        )
    if root_type and account.get("root_type") != root_type:
        frappe.throw(_("Account {0} must have Root Type {1}.").format(account_name, root_type))
    if account.get("account_currency") != company_currency:
        frappe.throw(
            _("Account {0} must use company currency {1}.").format(account_name, company_currency)
        )
    return account.get("name")


def _resolve_accounting_setup(company: str) -> DirectSaleAccountingSetup:
    company_details = frappe.db.get_value(
        "Company",
        company,
        ["name", "default_currency", "cost_center"],
        as_dict=True,
    )
    if not company_details:
        frappe.throw(_("Company {0} does not exist.").format(company))

    company_currency = company_details.get("default_currency")
    if not company_currency:
        frappe.throw(_("Company {0} must have a default currency.").format(company))

    receivable_account = _resolve_account(
        RECEIVABLE_ACCOUNT_NAME,
        company,
        company_currency,
        account_type="Receivable",
        root_type="Asset",
    )
    revenue_account = _resolve_account(
        REVENUE_ACCOUNT_NAME,
        company,
        company_currency,
        root_type="Income",
    )
    return DirectSaleAccountingSetup(
        company_currency=company_currency,
        cost_center=company_details.get("cost_center"),
        receivable_account=receivable_account,
        revenue_account=revenue_account,
    )


def _journal_entry_rows(doc: "Document", *, active_only: bool) -> list[dict]:
    rows_by_name: dict[str, dict] = {}
    linked_name = doc.get("custom_direct_sale_journal_entry")
    if linked_name:
        linked = frappe.db.get_value(
            "Journal Entry",
            linked_name,
            ["name", "docstatus", "custom_direct_sale_delivery_note"],
            as_dict=True,
        )
        if linked and (not active_only or linked.get("docstatus") != 2):
            rows_by_name[linked.get("name")] = linked

    filters: dict[str, object] = {"custom_direct_sale_delivery_note": doc.name}
    if active_only:
        filters["docstatus"] = ["!=", 2]
    for row in frappe.get_all(
        "Journal Entry",
        filters=filters,
        fields=["name", "docstatus", "custom_direct_sale_delivery_note"],
        limit_page_length=0,
    ):
        rows_by_name[row.get("name")] = row

    for row in rows_by_name.values():
        delivery_note_name = row.get("custom_direct_sale_delivery_note")
        if delivery_note_name and delivery_note_name != doc.name:
            frappe.throw(
                _("Journal Entry {0} is linked to a different Delivery Note.").format(row.get("name"))
            )
    return list(rows_by_name.values())


def _set_delivery_note_link(doc: "Document", journal_entry_name: str | None) -> None:
    if doc.get("custom_direct_sale_journal_entry") == journal_entry_name:
        return
    frappe.db.set_value(
        "Delivery Note",
        doc.name,
        "custom_direct_sale_journal_entry",
        journal_entry_name,
        update_modified=False,
    )
    doc.set("custom_direct_sale_journal_entry", journal_entry_name)


def _set_delivery_note_billing_complete(doc: "Document") -> None:
    doc.set("per_billed", 100)
    frappe.db.set_value(
        "Delivery Note",
        doc.name,
        "per_billed",
        100,
        update_modified=False,
    )
    doc.set_status(update=True, update_modified=False)


def _validate_journal_entry_delivery_note_link(journal_entry: "Document", doc: "Document") -> None:
    if journal_entry.get("custom_direct_sale_delivery_note") != doc.name:
        frappe.throw(
            _("Journal Entry {0} is not linked to Delivery Note {1}.").format(
                journal_entry.name,
                doc.name,
            )
        )


def _reuse_active_journal_entry(doc: "Document") -> str | None:
    active_entries = _journal_entry_rows(doc, active_only=True)
    if len(active_entries) > 1:
        frappe.throw(
            _("Multiple active Direct Sale Journal Entries exist for Delivery Note {0}.").format(
                doc.name
            )
        )
    if not active_entries:
        return None

    journal_entry = active_entries[0]
    journal_entry_name = journal_entry.get("name")
    if journal_entry.get("docstatus") != 1:
        frappe.throw(
            _("Draft Direct Sale Journal Entry {0} already exists for Delivery Note {1}.").format(
                journal_entry_name, doc.name
            )
        )
    if not journal_entry.get("custom_direct_sale_delivery_note"):
        frappe.db.set_value(
            "Journal Entry",
            journal_entry_name,
            "custom_direct_sale_delivery_note",
            doc.name,
            update_modified=False,
        )
    _set_delivery_note_link(doc, journal_entry_name)
    return journal_entry_name


def create_direct_sale_journal_entry(doc: "Document", method: str | None = None) -> str | None:
    del method
    if doc.get("custom_billing_mode") != DIRECT_SALE:
        return None

    _validate_direct_sale_document(doc)
    if existing_name := _reuse_active_journal_entry(doc):
        _set_delivery_note_billing_complete(doc)
        return existing_name

    setup = _resolve_accounting_setup(doc.company)
    amount = _delivery_note_amount(doc)
    revenue_row = {
        "account": setup.revenue_account,
        "credit_in_account_currency": amount,
    }
    if setup.cost_center:
        revenue_row["cost_center"] = setup.cost_center

    journal_entry = frappe.get_doc(
        {
            "doctype": "Journal Entry",
            "voucher_type": "Journal Entry",
            "company": doc.company,
            "posting_date": doc.posting_date,
            "user_remark": f"Direct Sale revenue for Delivery Note {doc.name}",
            "custom_direct_sale_delivery_note": doc.name,
            "accounts": [
                {
                    "account": setup.receivable_account,
                    "party_type": "Customer",
                    "party": doc.customer,
                    "debit_in_account_currency": amount,
                },
                revenue_row,
            ],
        }
    )
    journal_entry.flags.ignore_permissions = True
    journal_entry.insert()
    journal_entry.submit()
    if journal_entry.docstatus != 1:
        frappe.throw(_("Direct Sale Journal Entry could not be submitted."))

    _set_delivery_note_link(doc, journal_entry.name)
    _set_delivery_note_billing_complete(doc)
    return journal_entry.name


def cancel_direct_sale_journal_entry(doc: "Document", method: str | None = None) -> None:
    del method
    if doc.get("custom_billing_mode") != DIRECT_SALE:
        return

    entries = _journal_entry_rows(doc, active_only=False)
    active_entries = [entry for entry in entries if entry.get("docstatus") != 2]
    if len(active_entries) > 1:
        frappe.throw(
            _("Multiple active Direct Sale Journal Entries exist for Delivery Note {0}.").format(
                doc.name
            )
        )
    if not active_entries:
        return

    entry = active_entries[0]
    journal_entry = frappe.get_doc("Journal Entry", entry.get("name"))
    _validate_journal_entry_delivery_note_link(journal_entry, doc)
    try:
        if entry.get("docstatus") == 0:
            if doc.get("custom_direct_sale_journal_entry") == journal_entry.name:
                _set_delivery_note_link(doc, None)
            journal_entry.delete(ignore_permissions=True)
        elif entry.get("docstatus") == 1:
            journal_entry.flags.ignore_permissions = True
            journal_entry.ignore_linked_doctypes = ("Delivery Note",)
            journal_entry.cancel()
    except Exception as exc:
        frappe.throw(
            _("Unable to cancel Direct Sale Journal Entry {0}: {1}").format(
                entry.get("name"), str(exc)
            )
        )
