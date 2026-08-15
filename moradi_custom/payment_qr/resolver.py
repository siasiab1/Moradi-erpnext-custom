from __future__ import annotations

from dataclasses import dataclass

import frappe

from moradi_custom.payment_qr.epc import EPCValidationError, normalize_bic, normalize_iban


@dataclass(frozen=True, slots=True)
class BeneficiaryBankAccount:
    company: str
    beneficiary_name: str
    iban: str
    bic: str
    bank_account: str


def resolve_beneficiary_bank_account(company: str) -> BeneficiaryBankAccount:
    beneficiary_name = frappe.db.get_value("Company", company, "company_name")
    if not beneficiary_name:
        raise EPCValidationError(f"Company {company!r} has no company name")

    accounts = frappe.get_all(
        "Bank Account",
        filters={
            "company": company,
            "is_company_account": 1,
            "is_default": 1,
            "disabled": 0,
        },
        fields=["name", "iban", "bank"],
        order_by="modified desc",
        limit=2,
    )
    if not accounts:
        raise EPCValidationError(f"Company {company!r} has no enabled default company Bank Account")
    if len(accounts) > 1:
        raise EPCValidationError(f"Company {company!r} has multiple enabled default company Bank Accounts")

    account = accounts[0]
    iban = normalize_iban(account.iban)
    if not iban:
        raise EPCValidationError(f"Bank Account {account.name!r} has no IBAN")
    bic = normalize_bic(frappe.db.get_value("Bank", account.bank, "swift_number") if account.bank else "")
    return BeneficiaryBankAccount(
        company=company,
        beneficiary_name=beneficiary_name.strip(),
        iban=iban,
        bic=bic,
        bank_account=account.name,
    )

