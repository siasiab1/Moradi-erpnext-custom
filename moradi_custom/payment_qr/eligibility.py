from __future__ import annotations

from decimal import Decimal, InvalidOperation


def _decimal(value: object) -> Decimal:
    try:
        return Decimal(str(value or 0))
    except (InvalidOperation, ValueError, TypeError):
        return Decimal("0")


def select_payable_amount(
    *,
    currency: str | None,
    docstatus: int,
    outstanding_amount: object,
    rounded_total: object,
    grand_total: object,
) -> Decimal | None:
    if (currency or "").upper() != "EUR" or docstatus == 2:
        return None

    outstanding = _decimal(outstanding_amount)
    if docstatus == 1:
        return outstanding if outstanding > 0 else None

    for value in (outstanding, _decimal(rounded_total), _decimal(grand_total)):
        if value > 0:
            return value
    return None

