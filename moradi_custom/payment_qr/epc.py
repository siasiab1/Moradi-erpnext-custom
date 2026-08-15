from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

EPC_MAX_PAYLOAD_BYTES = 331
EPC_MAX_QR_VERSION = 13
EPC_MAX_BENEFICIARY_LENGTH = 70
EPC_MAX_REMITTANCE_LENGTH = 140
EPC_MAX_AMOUNT = Decimal("999999999.99")

EEA_COUNTRY_CODES = frozenset(
    {
        "AT",
        "BE",
        "BG",
        "HR",
        "CY",
        "CZ",
        "DE",
        "DK",
        "EE",
        "ES",
        "FI",
        "FR",
        "GR",
        "HU",
        "IE",
        "IS",
        "IT",
        "LI",
        "LT",
        "LU",
        "LV",
        "MT",
        "NL",
        "NO",
        "PL",
        "PT",
        "RO",
        "SE",
        "SI",
        "SK",
    }
)

_IBAN_PATTERN = re.compile(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]{11,30}$")
_BIC_PATTERN = re.compile(r"^[A-Z]{6}[A-Z0-9]{2}(?:[A-Z0-9]{3})?$")


class EPCValidationError(ValueError):
    """Raised when payment data cannot form a compliant EPC QR payload."""


@dataclass(frozen=True, slots=True)
class EPCPayment:
    beneficiary_name: str
    iban: str
    amount: Decimal | str | int | float
    remittance: str
    bic: str = ""
    currency: str = "EUR"


def normalize_iban(value: str | None) -> str:
    return re.sub(r"\s+", "", value or "").upper()


def normalize_bic(value: str | None) -> str:
    return re.sub(r"\s+", "", value or "").upper()


def _validate_text_line(value: str, label: str, maximum: int) -> str:
    normalized = (value or "").strip()
    if not normalized:
        raise EPCValidationError(f"{label} is required")
    if "\r" in normalized or "\n" in normalized:
        raise EPCValidationError(f"{label} must not contain line breaks")
    if len(normalized) > maximum:
        raise EPCValidationError(f"{label} exceeds {maximum} characters")
    try:
        normalized.encode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise EPCValidationError(f"{label} is not valid UTF-8") from exc
    return normalized


def _validate_iban(value: str | None) -> str:
    iban = normalize_iban(value)
    if not iban:
        raise EPCValidationError("IBAN is required")
    if not _IBAN_PATTERN.fullmatch(iban):
        raise EPCValidationError("IBAN has an invalid format")

    rearranged = iban[4:] + iban[:4]
    numeric = "".join(str(ord(char) - 55) if char.isalpha() else char for char in rearranged)
    if int(numeric) % 97 != 1:
        raise EPCValidationError("IBAN checksum is invalid")
    return iban


def _validate_bic(value: str | None, iban: str) -> str:
    bic = normalize_bic(value)
    if bic and not _BIC_PATTERN.fullmatch(bic):
        raise EPCValidationError("BIC has an invalid format")
    if not bic and iban[:2] not in EEA_COUNTRY_CODES:
        raise EPCValidationError("BIC is required when the beneficiary bank is outside the EEA")
    return bic


def format_amount(value: Decimal | str | int | float) -> str:
    try:
        amount = Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError) as exc:
        raise EPCValidationError("Amount is not a valid decimal") from exc
    if not amount.is_finite() or amount < Decimal("0.01"):
        raise EPCValidationError("Amount must be at least EUR 0.01")
    if amount > EPC_MAX_AMOUNT:
        raise EPCValidationError(f"Amount exceeds EPC maximum {EPC_MAX_AMOUNT}")
    return f"{amount:.2f}"


def build_epc_payload(payment: EPCPayment) -> str:
    currency = (payment.currency or "").strip().upper()
    if currency != "EUR":
        raise EPCValidationError("EPC payment QR supports EUR only")

    beneficiary = _validate_text_line(
        payment.beneficiary_name, "Beneficiary name", EPC_MAX_BENEFICIARY_LENGTH
    )
    iban = _validate_iban(payment.iban)
    bic = _validate_bic(payment.bic, iban)
    remittance = _validate_text_line(
        payment.remittance, "Unstructured remittance", EPC_MAX_REMITTANCE_LENGTH
    )
    amount = format_amount(payment.amount)

    # Purpose and structured remittance are intentionally empty. The final populated
    # field has no trailing line separator.
    lines = ["BCD", "002", "1", "SCT", bic, beneficiary, iban, f"EUR{amount}", "", "", remittance]
    payload = "\n".join(lines)
    try:
        payload_bytes = payload.encode("utf-8", errors="strict")
    except UnicodeError as exc:
        raise EPCValidationError("Payload is not valid UTF-8") from exc
    if len(payload_bytes) > EPC_MAX_PAYLOAD_BYTES:
        raise EPCValidationError(
            f"EPC payload is {len(payload_bytes)} bytes; maximum is {EPC_MAX_PAYLOAD_BYTES}"
        )
    return payload

