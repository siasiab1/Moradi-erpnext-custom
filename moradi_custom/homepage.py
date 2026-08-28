"""Root website routing for the unified Moradi Food homepage."""

from __future__ import annotations

import frappe


KATALOG_ROUTE = "katalog"


def route_root_to_katalog() -> None:
    """Internally resolve website GET/HEAD `/` to the authoritative Katalog."""
    request = getattr(frappe.local, "request", None)
    if request and request.path == "/" and request.method in {"GET", "HEAD"}:
        frappe.local.flags.home_page = KATALOG_ROUTE
