from __future__ import annotations

import hashlib
import json
from typing import Any

import frappe
from frappe import _
from frappe.utils import flt, nowdate

from moradi_custom.catalog.config import get_invoice_warehouse
from moradi_custom.catalog.permissions import require_portal_customer
from moradi_custom.catalog.sales_invoice import (
    IDEMPOTENCY_TOKEN,
    IDEMPOTENCY_TTL_SECONDS,
    _clean_selections,
    _company,
    _validate_items,
)


def build_sales_order(items: Any):
    """Rebuild a customer order solely from authenticated ERPNext data."""
    customer = require_portal_customer()
    selections = _clean_selections(items)
    _validate_items(selections, check_read_permission=False)

    company = _company()
    warehouse = get_invoice_warehouse(company=company)
    request_user = frappe.session.user
    try:
        # Website Users deliberately have no Desk access to Customer/Item. Run
        # only the standard document reconstruction under the service account;
        # identity and minimal intent were already verified above.
        frappe.set_user("Administrator")
        order = frappe.new_doc("Sales Order")
        order.company = company
        order.customer = customer.name
        order.transaction_date = nowdate()
        order.delivery_date = nowdate()
        order.set_warehouse = warehouse
        order.flags.ignore_permissions = True
        for selection in selections:
            order.append(
                "items",
                {
                    "item_code": selection["item_code"],
                    "qty": selection["qty"],
                    "uom": selection["uom"],
                    "warehouse": warehouse,
                    "delivery_date": order.delivery_date,
                },
            )

        # Standard ERPNext controllers resolve conversion, prices, currency and tax.
        # The browser supplies only item_code, uom and qty.
        order.run_method("set_missing_values")
        order.run_method("set_taxes")
        order.run_method("set_taxes_and_charges")
        order.run_method("calculate_taxes_and_totals")
    finally:
        frappe.set_user(request_user)
    if any(
        flt(row.rate) <= 0 and flt(row.price_list_rate) <= 0
        for row in order.items
        if not row.get("is_free_item")
    ):
        frappe.throw(
            _("Für einen oder mehrere Artikel ist kein gültiger Verkaufspreis hinterlegt."),
            frappe.ValidationError,
        )
    return order


def _payload_digest(user: str, selections: list[dict[str, Any]]) -> str:
    serialized = json.dumps(
        {"user": user, "items": selections},
        sort_keys=True,
        separators=(",", ":"),
    )
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()


def create_draft(items: Any, idempotency_token: str) -> dict[str, str]:
    customer = require_portal_customer()
    user = frappe.session.user
    token = str(idempotency_token or "").strip()
    if not IDEMPOTENCY_TOKEN.fullmatch(token):
        frappe.throw(_("Die Anforderungskennung ist ungültig."), frappe.ValidationError)

    selections = _clean_selections(items)
    digest = _payload_digest(user, selections)
    token_hash = hashlib.sha256(f"{user}:{token}".encode()).hexdigest()
    lock_key = f"moradi_catalog_order_lock:{token_hash}"
    cache_key = f"moradi_catalog_order_result:{token_hash}"

    with frappe.cache.lock(lock_key, timeout=45, blocking_timeout=10):
        cached = frappe.cache.get_value(cache_key)
        if cached:
            cached = json.loads(cached) if isinstance(cached, str) else cached
            if cached.get("digest") != digest:
                frappe.throw(
                    _("Diese Anforderungskennung wurde bereits verwendet."),
                    frappe.ValidationError,
                )
            return {"name": cached["name"], "route": cached["route"]}

        order = build_sales_order(selections)
        if order.customer != customer.name:
            frappe.throw(_("Die Kundenidentität konnte nicht sicher bestätigt werden."))
        try:
            frappe.set_user("Administrator")
            order.owner = user
            order.modified_by = user
            order.insert(ignore_permissions=True)
            # Frappe stamps the current service account during insert. Restore
            # the authenticated portal user as the Draft's auditable owner.
            frappe.db.set_value(
                "Sales Order",
                order.name,
                {"owner": user, "modified_by": user},
                update_modified=False,
            )
            order.owner = user
            order.modified_by = user
        finally:
            frappe.set_user(user)
        if order.docstatus != 0:
            frappe.throw(_("Der Auftragsentwurf konnte nicht sicher erstellt werden."))

        result = {"name": order.name, "route": f"/katalog?order={order.name}"}
        frappe.cache.set_value(
            cache_key,
            json.dumps({**result, "digest": digest}),
            expires_in_sec=IDEMPOTENCY_TTL_SECONDS,
        )
        return result
