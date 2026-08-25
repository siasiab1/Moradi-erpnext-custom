"""Website-only Moradi branding without changing global Frappe settings."""

import frappe


LOGIN_LOGO_URL = "/assets/moradi_custom/images/moradi-logo.jpg"
LOGIN_STYLESHEET_URL = "/assets/moradi_custom/css/moradi-login-branding.css"
PORTAL_STYLESHEET_URL = "/assets/moradi_custom/css/moradi-portal-watermark.css"

# Keep this allow-list aligned with ERPNext's customer-facing standard portal
# menu. Route-family matching also covers document detail pages such as
# /invoices/ACC-SINV-2026-00001 without affecting similarly named Desk routes.
CUSTOMER_PORTAL_ROUTE_ROOTS = frozenset(
    {
        "addresses",
        "customer",
        "invoices",
        "issues",
        "material-requests",
        "me",
        "orders",
        "project",
        "quotations",
        "shipments",
        "tasks",
        "timesheets",
    }
)


def _append_stylesheet(context, stylesheet_url):
    stylesheets = list(context.get("web_include_css") or [])
    if stylesheet_url not in stylesheets:
        stylesheets.append(stylesheet_url)
    context.web_include_css = stylesheets


def is_customer_portal_route(route):
    """Return whether a website route belongs to the customer portal."""
    normalized_route = (route or "").strip("/")
    route_root = normalized_route.partition("/")[0]
    return route_root in CUSTOMER_PORTAL_ROUTE_ROOTS


def update_website_context(context):
    """Apply isolated branding to login and customer-portal website routes."""
    route = (getattr(frappe.local, "path", "") or "").strip("/")
    if route == "login":
        context.logo = LOGIN_LOGO_URL
        _append_stylesheet(context, LOGIN_STYLESHEET_URL)
    elif is_customer_portal_route(route):
        _append_stylesheet(context, PORTAL_STYLESHEET_URL)
