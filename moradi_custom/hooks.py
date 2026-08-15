app_name = "moradi_custom"
app_title = "Moradi Custom"
app_publisher = "Moradi Food"
app_description = "Moradi Food ERPNext business customizations"
app_email = ""
app_license = "Proprietary"

required_apps = ["erpnext", "print_designer"]

after_install = "moradi_custom.install.after_install"
after_migrate = "moradi_custom.install.after_migrate"

doc_events = {
    "Sales Invoice": {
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
    "Payment Reconciliation": [
        "moradi_custom.payment_qr.extensions.PaymentReconciliationQRRefreshMixin"
    ]
}

