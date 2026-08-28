from __future__ import annotations

import frappe
from frappe.utils import get_url
from frappe.utils.data import get_host_name_from_request

from moradi_custom.catalog.permissions import (
    can_access_desk,
    is_portal_customer,
    is_salesperson,
)


def get_context(context):
    context.no_cache = 1
    context.active_page = "catalog"
    context.is_guest = frappe.session.user == "Guest"
    context.seller_mode = is_salesperson()
    context.customer_mode = not context.seller_mode and is_portal_customer()
    context.can_access_desk = can_access_desk()
    context.internal_non_seller = context.can_access_desk and not context.seller_mode
    context.order_mode = context.seller_mode or context.customer_mode
    context.user_mode = (
        "seller"
        if context.seller_mode
        else "customer"
        if context.customer_mode
        else "internal"
        if context.internal_non_seller
        else "guest"
        if context.is_guest
        else "website"
    )
    context.current_user = None if context.is_guest else frappe.session.user
    request_origin = get_host_name_from_request()
    context.canonical_url = (
        f"{request_origin.rstrip('/')}/" if request_origin else get_url("/")
    )
    context.csrf_token = frappe.sessions.get_csrf_token()
    return context
