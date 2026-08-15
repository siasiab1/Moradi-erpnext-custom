from __future__ import annotations

from moradi_custom.payment_qr.events import _refresh_sales_invoices


class PaymentReconciliationQRRefreshMixin:
    def reconcile_allocations(self, *args, **kwargs):
        sales_invoices = {
            row.invoice_number
            for row in self.get("allocation", [])
            if row.invoice_type == "Sales Invoice" and row.invoice_number
        }
        result = super().reconcile_allocations(*args, **kwargs)
        _refresh_sales_invoices(sales_invoices)
        return result

