# Moradi ERPNext Custom

Moradi Food business customizations for ERPNext v16.

## EPC payment QR

The app generates EPC069-12 v3.1 / payload version 002 payment QR codes for
eligible EUR Sales Invoices. It resolves the beneficiary name, IBAN, and BIC
from the invoice company and its enabled default company Bank Account. No bank
details are stored in source code.

The QR is refreshed after invoice and standard payment/reconciliation events.
For submitted invoices it always represents `outstanding_amount`; a saved Draft
may fall back to `rounded_total` and then `grand_total`. Paid, cancelled,
non-EUR, or invalid invoices have their managed QR removed.

`after_install` and `after_migrate` create the three hidden/read-only Sales
Invoice custom fields and idempotently patch only the body/layout JSON of the
`MF Sales Invoice Landscape` Print Designer format.

QR images are attached to their Sales Invoice as public File records with a
full SHA-256 filename. This is intentional: the installed Print Designer PDF
renderer fetches image assets without a Desk session cookie and cannot render a
private File. The content is already present on the customer invoice, and the
cryptographic filename prevents practical URL guessing. Only files with the
app's managed prefix and matching attachment metadata are ever removed.

The runtime dependency is declared in `pyproject.toml`. Run the pure tests with:

```shell
python -m unittest discover -s moradi_custom/payment_qr/tests -p "test_*.py"
```
