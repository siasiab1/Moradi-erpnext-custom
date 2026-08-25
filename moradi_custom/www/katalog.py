from __future__ import annotations

import frappe

from moradi_custom.catalog.permissions import is_portal_customer, is_salesperson


def get_context(context):
    context.no_cache = 1
    context.seller_mode = is_salesperson()
    context.customer_mode = not context.seller_mode and is_portal_customer()
    context.order_mode = context.seller_mode or context.customer_mode
    context.user_mode = (
        "seller" if context.seller_mode else "customer" if context.customer_mode else "guest"
    )
    context.current_user = None if frappe.session.user == "Guest" else frappe.session.user
    context.csrf_token = frappe.sessions.get_csrf_token()
    return context
