from __future__ import annotations

from frappe.utils import get_url
from frappe.utils.data import get_host_name_from_request

from moradi_custom.www.katalog import get_context as get_catalog_context


def get_context(context):
    get_catalog_context(context)
    context.active_page = "about"
    request_origin = get_host_name_from_request()
    context.canonical_url = (
        f"{request_origin.rstrip('/')}/ueber-uns"
        if request_origin
        else get_url("/ueber-uns")
    )
    return context
