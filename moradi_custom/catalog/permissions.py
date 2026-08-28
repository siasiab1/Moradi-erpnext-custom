from __future__ import annotations

import frappe
from frappe import _


def get_user_type(*, user: str | None = None) -> str | None:
    user = user or frappe.session.user
    if not user or user == "Guest":
        return None
    return frappe.db.get_value("User", user, "user_type", cache=True)


def can_access_desk(*, user: str | None = None) -> bool:
    """Return Frappe's server-side Desk-capability classification.

    Frappe reserves Desk for ``System User`` accounts. This website hint does
    not replace the authorization enforced by the Desk route itself.
    """
    return get_user_type(user=user) == "System User"


def is_salesperson() -> bool:
    user = frappe.session.user
    if not user or user == "Guest":
        return False

    if not can_access_desk(user=user):
        return False

    return all(
        (
            frappe.has_permission("Sales Invoice", ptype="create", user=user),
            frappe.has_permission("Item", ptype="read", user=user),
            frappe.has_permission("Customer", ptype="read", user=user),
        )
    )


def require_salesperson() -> str:
    if not is_salesperson():
        frappe.throw(
            _("Sie haben keine Berechtigung, einen Rechnungsentwurf zu erstellen."),
            frappe.PermissionError,
        )
    return frappe.session.user


def require_customer_search_access() -> str:
    """Authorize the narrow Seller-only Customer picker capability."""
    user = frappe.session.user
    allowed = all(
        (
            can_access_desk(user=user),
            frappe.has_permission("Sales Invoice", ptype="create", user=user),
            frappe.has_permission("Customer", ptype="read", user=user),
        )
    )
    if not allowed:
        frappe.throw(
            _("Sie haben keine Berechtigung, Kunden für den Verkauf zu suchen."),
            frappe.PermissionError,
        )
    return user


def require_customer_read(customer: str):
    if not customer:
        frappe.throw(_("Bitte wählen Sie zuerst einen Kunden aus."), frappe.ValidationError)
    if not frappe.db.exists("Customer", customer):
        frappe.throw(_("Der ausgewählte Kunde ist nicht gültig."), frappe.ValidationError)

    customer_doc = frappe.get_doc("Customer", customer)
    customer_doc.check_permission("read")
    if customer_doc.get("disabled"):
        frappe.throw(_("Der ausgewählte Kunde ist deaktiviert."), frappe.ValidationError)
    return customer_doc


def get_portal_customer(*, user: str | None = None, required: bool = False):
    """Resolve exactly one enabled Customer linked to a Website User's Contact.

    Customer identity always comes from the authenticated session. It is never
    accepted from the browser.
    """
    user = user or frappe.session.user
    denied = _("Ihr Benutzerkonto ist keinem eindeutigen Kundenkonto zugeordnet.")
    if not user or user == "Guest":
        if required:
            frappe.throw(_("Bitte melden Sie sich als Kunde an."), frappe.PermissionError)
        return None

    if get_user_type(user=user) != "Website User":
        if required:
            frappe.throw(denied, frappe.PermissionError)
        return None

    contacts = frappe.get_all(
        "Contact",
        filters={"user": user},
        pluck="name",
        limit_page_length=0,
    )
    customers = set()
    if contacts:
        customers.update(
            frappe.get_all(
                "Dynamic Link",
                filters={
                    "parenttype": "Contact",
                    "parent": ["in", contacts],
                    "link_doctype": "Customer",
                },
                pluck="link_name",
                limit_page_length=0,
            )
        )

    enabled = sorted(
        name
        for name in customers
        if frappe.db.exists("Customer", name)
        and not frappe.db.get_value("Customer", name, "disabled")
    )
    if len(enabled) != 1:
        if required:
            frappe.throw(denied, frappe.PermissionError)
        return None
    return frappe.get_doc("Customer", enabled[0])


def is_portal_customer() -> bool:
    return get_portal_customer(required=False) is not None


def require_portal_customer():
    return get_portal_customer(required=True)
