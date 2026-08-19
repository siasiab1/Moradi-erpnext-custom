from __future__ import annotations

from typing import TYPE_CHECKING

from moradi_custom.direct_sale.delivery_note import DIRECT_SALE

if TYPE_CHECKING:
    from frappe.model.document import Document


def set_direct_sale_billing_complete(doc: "Document", method: str | None = None) -> None:
    del method
    if doc.get("custom_billing_mode") == DIRECT_SALE:
        doc.set("per_billed", 100)
