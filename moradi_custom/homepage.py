"""Root website routing for the unified Moradi Food homepage."""

from __future__ import annotations

import frappe


KATALOG_ROUTE = "katalog"


def route_root_to_katalog() -> None:
    """Internally resolve website GET/HEAD `/` to the authoritative Katalog.

    Frappe calls ``before_request`` before its website path resolver. Setting
    the request-local home-page flag avoids a browser-visible redirect and
    takes precedence over role and Portal Settings defaults for this request.
    Direct Desk and every non-root route retain Frappe's standard behavior.
    """
    request = getattr(frappe.local, "request", None)
    if request and request.path == "/" and request.method in {"GET", "HEAD"}:
        frappe.local.flags.home_page = KATALOG_ROUTE
