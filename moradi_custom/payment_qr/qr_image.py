from __future__ import annotations

from io import BytesIO

import segno

from moradi_custom.payment_qr.epc import EPC_MAX_QR_VERSION, EPCValidationError


def generate_qr_png(payload: str, *, scale: int = 10, border: int = 4) -> bytes:
    if border < 4:
        raise EPCValidationError("QR quiet zone must be at least four modules")
    qr = segno.make_qr(
        payload,
        error="m",
        encoding="utf-8",
        eci=True,
        boost_error=False,
    )
    if not isinstance(qr.version, int) or qr.version > EPC_MAX_QR_VERSION:
        raise EPCValidationError(
            f"QR version {qr.version} exceeds EPC maximum version {EPC_MAX_QR_VERSION}"
        )

    output = BytesIO()
    qr.save(output, kind="png", scale=scale, border=border, dark="#000000", light="#ffffff")
    return output.getvalue()
