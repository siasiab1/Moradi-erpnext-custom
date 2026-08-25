app_name = "moradi_custom"
app_title = "Moradi Custom"
app_publisher = "Moradi Food"
app_description = "Moradi Food ERPNext business customizations"
app_email = ""
app_license = "Proprietary"

required_apps = ["erpnext", "print_designer"]

# Serve the Moradi Food website landing page to guests at the site root.
home_page = "index"

# Apply isolated website branding to login and customer-portal routes; native
# branding settings would also affect Desk, password reset, and outgoing email.
update_website_context = "moradi_custom.login_branding.update_website_context"

after_install = "moradi_custom.install.after_install"
after_migrate = "moradi_custom.install.after_migrate"

# Use a zero-inset managed header/footer only for MF Dunning Portrait. The
# implementation delegates to Frappe's default renderer for all other formats.
pdf_header_html = "moradi_custom.dunning_print_format.render_pdf_header_html"
pdf_footer_html = "moradi_custom.dunning_print_format.render_pdf_header_html"

doctype_js = {
    "Delivery Note": "public/js/direct_sale.js",
    "Sales Order": "public/js/direct_sale.js",
}

doc_events = {
    "Sales Order": {
        "before_validate": "moradi_custom.direct_sale.sales_order.set_direct_sale_billing_complete",
    },
    "Delivery Note": {
        "before_validate": "moradi_custom.direct_sale.delivery_note.sync_billing_mode",
        "on_submit": "moradi_custom.direct_sale.accounting.create_direct_sale_journal_entry",
        "before_cancel": "moradi_custom.direct_sale.accounting.cancel_direct_sale_journal_entry",
    },
    "Sales Invoice": {
        "before_validate": "moradi_custom.direct_sale.sales_invoice.validate_direct_sale_invoice_block",
        "on_update": "moradi_custom.payment_qr.events.sales_invoice_changed",
        "on_submit": "moradi_custom.payment_qr.events.sales_invoice_changed",
        "on_update_after_submit": "moradi_custom.payment_qr.events.sales_invoice_changed",
        "on_cancel": "moradi_custom.payment_qr.events.sales_invoice_changed",
    },
    "Payment Entry": {
        "on_submit": "moradi_custom.payment_qr.events.payment_entry_changed",
        "on_update_after_submit": "moradi_custom.payment_qr.events.payment_entry_changed",
        "on_cancel": "moradi_custom.payment_qr.events.payment_entry_changed",
    },
    "Journal Entry": {
        "on_submit": "moradi_custom.payment_qr.events.journal_entry_changed",
        "on_update_after_submit": "moradi_custom.payment_qr.events.journal_entry_changed",
        "on_cancel": "moradi_custom.payment_qr.events.journal_entry_changed",
    },
    "Unreconcile Payment": {
        "on_submit": "moradi_custom.payment_qr.events.unreconcile_payment_changed",
    },
}

extend_doctype_class = {
    "Email Queue": [
        "moradi_custom.email_inline.email_queue.MoradiEmailQueueInlineLogoMixin"
    ],
    "Payment Reconciliation": [
        "moradi_custom.payment_qr.extensions.PaymentReconciliationQRRefreshMixin"
    ]
}

