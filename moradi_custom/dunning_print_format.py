from __future__ import annotations

import frappe


PRINT_FORMAT_NAME = "MF Dunning Portrait"
PRINT_FORMAT_DOCTYPE = "Dunning"


HTML = r"""
{% set company = frappe.db.get_value(
    "Company", doc.company,
    ["company_name", "tax_id", "company_logo", "email", "phone_no"],
    as_dict=1
) or {} %}
{% set bank_account = frappe.db.get_value(
    "Bank Account",
    {"company": doc.company, "is_company_account": 1, "is_default": 1},
    ["iban", "bank"],
    as_dict=1
) or {} %}
{% set bic = frappe.db.get_value("Bank", bank_account.bank, "swift_number") if bank_account.bank else "" %}
{% set customer_number = frappe.db.get_value("Customer", doc.customer, "custom_customer_number") or "" %}

{% set company_name_raw = company.company_name or doc.company or "Moradi Food e.U." %}
{% set company_name = company_name_raw ~ "." if company_name_raw.endswith("e.U") else company_name_raw %}
{% set company_address = doc.company_address_display or "Logistikstraße 7, Halle B-Top 10<br>2102 Hagenbrunn, Österreich" %}
{% set company_email = company.email or "moradi.brm@gmail.com" %}
{% set company_phone = company.phone_no or "+43 660 2090000" %}
{% set company_uid = company.tax_id or "" %}
{% set logo_url = "/files/MoradiFoodLogo.png" %}

{% if "Mahnung 1" in (doc.dunning_type or "") %}
  {% set letter_title = "1. Mahnung" %}
{% elif "Mahnung 2" in (doc.dunning_type or "") %}
  {% set letter_title = "2. Mahnung" %}
{% elif "Inkasso" in (doc.dunning_type or "") %}
  {% set letter_title = "Letzte Zahlungsaufforderung / Inkasso" %}
{% else %}
  {% set letter_title = (doc.dunning_type or "Mahnung").replace("MF ", "").replace(" - MF", "") %}
{% endif %}

{% macro portrait_header(extra_class="") -%}
<div class="mf-header {{ extra_class }}">
  <div class="mf-header-logo"><img src="{{ logo_url }}" alt="Moradi Food"></div>
  <div class="mf-header-company">
    <strong>{{ company_name }}</strong>
    <span>{{ company_address | safe }}</span>
    {% if company_email %}<span>{{ company_email }}</span>{% endif %}
    {% if company_uid %}<span>UID: {{ company_uid }}</span>{% endif %}
  </div>
  <div class="mf-rule mf-rule-header"></div>
</div>
{%- endmacro %}

{% macro portrait_footer(extra_class="") -%}
<div class="mf-footer {{ extra_class }}">
  <div class="mf-rule mf-rule-footer"></div>
  <div class="mf-footer-grid">
    <div class="mf-footer-col mf-footer-left">
      <strong>{{ company_name }}</strong>
      <span>{{ company_address | safe }}</span>
    </div>
    <div class="mf-footer-col mf-footer-center">
      {% if company_email %}<span>{{ company_email }}</span>{% endif %}
      {% if company_phone %}<span>Tel. {{ company_phone }}</span>{% endif %}
    </div>
    <div class="mf-footer-col mf-footer-finance">
      {% if company_uid %}<span>UID: {{ company_uid }}</span>{% endif %}
      {% if bank_account.iban %}<span>IBAN: {{ bank_account.iban }}</span>{% endif %}
      {% if bic %}<span>BIC: {{ bic }}</span>{% endif %}
    </div>
  </div>
</div>
{%- endmacro %}

<div id="header-html">{{ portrait_header("mf-managed-header") }}</div>
{{ portrait_header("mf-screen-header") }}
<div id="footer-html">{{ portrait_footer("mf-managed-footer") }}</div>
{{ portrait_footer("mf-screen-footer") }}

<main class="mf-letter{% if 'Inkasso' in (doc.dunning_type or '') %} mf-letter-inkasso{% endif %}">
  <section class="mf-address-meta">
    <table class="mf-address-meta-table"><tr>
    <td class="mf-recipient">
      <strong>{{ doc.customer_name or doc.customer }}</strong>
      <div>{{ doc.address_display | safe }}</div>
      {% if customer_number %}<div class="mf-customer-number">Kunden-Nr.: {{ customer_number }}</div>{% endif %}
    </td>
    <td class="mf-meta-cell"><table class="mf-meta">
      <tr><th>Mahnung Nr.</th><td>{{ doc.name }}</td></tr>
      <tr><th>Datum</th><td>{{ doc.get_formatted("posting_date") }}</td></tr>
      {% if customer_number %}<tr><th>Kunden-Nr.</th><td>{{ customer_number }}</td></tr>{% endif %}
      <tr><th>Kunde</th><td>{{ doc.customer }}</td></tr>
    </table></td>
    </tr></table>
  </section>

  <section class="mf-title">
    <h1>{{ letter_title }}</h1>
  </section>

  <section class="mf-body-text">
    {{ (doc.body_text or "").replace("<p><br></p>", "").replace("<p><br /></p>", "") | safe }}
  </section>

  <section class="mf-overdue-block">
    <table class="mf-overdue-table">
      <thead>
        <tr>
          <th>Rechnung</th>
          <th>Fällig am</th>
          <th class="mf-number">Überfällige Tage</th>
          <th class="mf-number">Offener Betrag</th>
          <th class="mf-number">Zinsen</th>
        </tr>
      </thead>
      <tbody>
        {% for row in doc.overdue_payments %}
        <tr>
          <td>{{ row.sales_invoice }}</td>
          <td>{{ row.get_formatted("due_date", doc) }}</td>
          <td class="mf-number">{{ row.overdue_days }}</td>
          <td class="mf-number">{{ row.get_formatted("outstanding", doc) }}</td>
          <td class="mf-number">{{ row.get_formatted("interest", doc) }}</td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </section>

  <section class="mf-summary-wrap">
    <table class="mf-summary">
      <tr><th>Offener Rechnungsbetrag</th><td>{{ doc.get_formatted("total_outstanding") }}</td></tr>
      <tr><th>Mahn-/Betreibungskosten</th><td>{{ doc.get_formatted("dunning_fee") }}</td></tr>
      <tr><th>Verzugszinsen</th><td>{{ doc.get_formatted("total_interest") }}</td></tr>
      <tr class="mf-grand-total"><th>Gesamtbetrag</th><td>{{ doc.get_formatted("grand_total") }}</td></tr>
    </table>
  </section>

  {% if bank_account.iban or bic %}
  <section class="mf-payment">
    <h2>Zahlungsinformation</h2>
    <table class="mf-payment-grid">
      <tr><th>Zahlung an</th><td><strong>{{ company_name }}</strong></td>
      {% if bank_account.iban %}<th>IBAN</th><td><strong>{{ bank_account.iban }}</strong></td>{% endif %}</tr>
      <tr>{% if bic %}<th>BIC</th><td><strong>{{ bic }}</strong></td>{% endif %}
      {% if doc.overdue_payments | length == 1 %}
        <th>Verwendungszweck</th><td><strong>{{ doc.overdue_payments[0].sales_invoice }}</strong></td>
      {% endif %}</tr>
    </table>
  </section>
  {% endif %}

  {% if doc.closing_text %}
  <section class="mf-closing">
    {{ doc.closing_text.replace("<p><br></p>", "").replace("<p><br /></p>", "") | safe }}
  </section>
  {% endif %}
</main>
""".strip()


CSS = r"""
/* MF_DUNNING_PORTRAIT_V1 */
@page {
  size: A4 portrait;
}

html,
body,
.print-format {
  width: auto !important;
  min-height: 0 !important;
  margin: 0 !important;
  padding: 0 !important;
  color: #202a27;
  background: #fff;
  font-family: Arial, "Liberation Sans", sans-serif;
  font-size: 10pt;
  line-height: 1.48;
}

.print-format img {
  max-width: 100%;
}

.print-format {
  position: relative;
  margin-top: 36mm !important;
  margin-bottom: 23mm !important;
  margin-left: 15mm !important;
  margin-right: 15mm !important;
}

.mf-header {
  position: relative;
  height: 31mm;
}

.mf-header-logo {
  position: absolute;
  top: 0;
  left: 0;
  width: 48mm;
  height: 28mm;
}

.mf-header-logo img {
  display: block;
  width: 28mm;
  height: auto;
  max-height: 28mm;
  object-fit: contain;
  object-position: left center;
}

.mf-header-company {
  position: absolute;
  top: 1mm;
  right: 0;
  width: 90mm;
  padding-top: 1mm;
  text-align: right;
  font-size: 8.6pt;
  line-height: 1.34;
  color: #45534e;
}

.mf-header-company strong,
.mf-header-company span,
.mf-footer strong,
.mf-footer span {
  display: block;
}

.mf-header-company strong {
  margin-bottom: 1mm;
  color: #1f3d34;
  font-size: 9pt;
}

.mf-rule {
  position: absolute;
  left: 0;
  right: 0;
  height: 0;
  border-top: 0.45mm solid #1f3d34;
}

.mf-rule::after {
  content: "";
  position: absolute;
  top: -0.45mm;
  left: 0;
  width: 42mm;
  border-top: 0.45mm solid #c9a76a;
}

.mf-rule-header {
  bottom: 0;
}

.mf-footer {
  position: relative;
  height: 19mm;
  color: #45534e;
  font-size: 7.6pt;
  line-height: 1.27;
}

.mf-rule-footer {
  top: 0;
  border-top-width: 0.25mm;
}

.mf-rule-footer::after {
  top: -0.25mm;
  border-top-width: 0.25mm;
}

.mf-footer-grid {
  position: relative;
  width: 100%;
  padding-top: 3mm;
}

.mf-footer-col {
  position: absolute;
  top: 3mm;
  width: 31%;
}

.mf-footer-left {
  left: 0;
}

.mf-footer-center {
  left: 34.5%;
}

.mf-footer strong {
  color: #1f3d34;
}

.mf-footer-finance {
  right: 0;
  text-align: right;
}

.mf-letter {
  width: 100%;
  min-height: 0;
  padding-top: 1.5mm;
}

.mf-address-meta {
  min-height: 25mm;
  margin-bottom: 3mm;
}

.mf-address-meta-table {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
}

.mf-address-meta-table > tbody > tr > td {
  padding: 0;
  border: 0;
  vertical-align: top;
}

.mf-recipient {
  width: 58%;
  font-size: 9.7pt;
  line-height: 1.42;
}

.mf-recipient strong {
  display: block;
  margin-bottom: 1mm;
  font-size: 10pt;
}

.mf-recipient p,
.mf-recipient br:last-child {
  margin: 0;
}

.mf-customer-number {
  margin-top: 2mm;
  color: #66716d;
  font-size: 8.7pt;
}

.mf-meta {
  width: 100%;
  border-collapse: collapse;
  font-size: 8.8pt;
  line-height: 1.3;
}

.mf-meta th,
.mf-meta td {
  padding: 0 0 1.2mm;
  border: 0;
  vertical-align: top;
}

.mf-meta th {
  width: 29mm;
  color: #68736f;
  font-weight: 400;
  text-align: left;
}

.mf-meta td {
  color: #202a27;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.mf-title {
  margin: 0 0 3mm;
  padding-bottom: 1.5mm;
  border-bottom: 0.35mm solid #c9a76a;
}

.mf-title h1 {
  margin: 0;
  color: #1f3d34;
  font-size: 19pt;
  font-weight: 700;
  line-height: 1.12;
}

.mf-body-text {
  margin-bottom: 3mm;
  font-size: 9.6pt;
  line-height: 1.4;
}

.mf-body-text > .ql-editor,
.mf-closing > .ql-editor {
  padding: 0 !important;
  width: 100% !important;
  max-width: 100% !important;
  overflow: visible !important;
  white-space: normal !important;
}

.mf-body-text > .ql-editor > p:first-child {
  display: none;
}

.mf-body-text p,
.mf-closing p {
  margin: 0 0 1.5mm;
  overflow-wrap: break-word;
  word-wrap: break-word;
}

.mf-body-text p:empty,
.mf-body-text p:has(> br:only-child),
.mf-closing p:empty,
.mf-closing p:has(> br:only-child) {
  display: none;
}

.mf-overdue-block,
.mf-summary-wrap,
.mf-payment,
.mf-closing {
  break-inside: avoid;
  page-break-inside: avoid;
}

.mf-overdue-block {
  margin: 0 0 3mm;
}

.mf-overdue-table,
.mf-summary {
  width: 100%;
  border-collapse: collapse;
}

.mf-overdue-table {
  font-size: 8.8pt;
}

.mf-overdue-table thead {
  display: table-header-group;
}

.mf-overdue-table tr {
  break-inside: avoid;
  page-break-inside: avoid;
}

.mf-overdue-table th {
  padding: 2.2mm 2mm;
  border-top: 0.25mm solid #cfd5d2;
  border-bottom: 0.35mm solid #1f3d34;
  background: #f6f7f6;
  color: #1f3d34;
  font-size: 8.5pt;
  font-weight: 700;
  text-align: left;
}

.mf-overdue-table td {
  padding: 2.4mm 2mm;
  border-bottom: 0.2mm solid #dfe3e1;
  vertical-align: top;
}

.mf-number {
  text-align: right !important;
  white-space: nowrap;
}

.mf-summary-wrap {
  margin: 0 0 4mm;
}

.mf-summary {
  width: 82mm;
  margin-left: auto;
  margin-right: 0;
  font-size: 9.2pt;
}

.mf-summary th,
.mf-summary td {
  padding: 1.1mm 0 1.1mm 3mm;
  border: 0;
}

.mf-summary th {
  color: #4b5853;
  font-weight: 400;
  text-align: left;
}

.mf-summary td {
  color: #202a27;
  font-weight: 600;
  text-align: right;
  white-space: nowrap;
}

.mf-summary .mf-grand-total th,
.mf-summary .mf-grand-total td {
  padding-top: 2.2mm;
  border-top: 0.45mm solid #1f3d34;
  color: #1f3d34;
  font-size: 10.6pt;
  font-weight: 700;
}

.mf-payment {
  margin: 0 0 3mm;
  padding: 2mm 0 1mm;
  border-top: 0.25mm solid #d7dcda;
  border-bottom: 0.25mm solid #d7dcda;
}

.mf-payment h2 {
  margin: 0 0 2mm;
  color: #1f3d34;
  font-size: 10.2pt;
  font-weight: 700;
}

.mf-payment-grid {
  width: 100%;
  border-collapse: collapse;
  table-layout: fixed;
  font-size: 8.8pt;
  line-height: 1.3;
}

.mf-payment-grid th,
.mf-payment-grid td {
  padding: 0 0 1mm;
  border: 0;
  vertical-align: top;
}

.mf-payment-grid th {
  width: 18%;
  color: #68736f;
  font-weight: 400;
  text-align: left;
}

.mf-payment-grid td {
  width: 32%;
  padding-right: 4mm;
  overflow-wrap: anywhere;
}

.mf-closing {
  margin-top: 1mm;
  font-size: 9.6pt;
  line-height: 1.4;
}

.mf-closing p {
  display: block;
}

/* Keep the longer, legally worded Inkasso stage together on one A4 page. */
.mf-letter-inkasso {
  padding-top: 1mm;
}

.mf-letter-inkasso .mf-address-meta {
  min-height: 21mm;
  margin-bottom: 2mm;
}

.mf-letter-inkasso .mf-title {
  margin-bottom: 2mm;
  padding-bottom: 1mm;
}

.mf-letter-inkasso .mf-title h1 {
  font-size: 18pt;
}

.mf-letter-inkasso .mf-body-text {
  margin-bottom: 2mm;
  font-size: 9.1pt;
  line-height: 1.32;
}

.mf-letter-inkasso .mf-body-text p {
  margin-bottom: 0.9mm;
}

.mf-letter-inkasso .mf-overdue-block {
  margin-bottom: 2mm;
}

.mf-letter-inkasso .mf-overdue-table th,
.mf-letter-inkasso .mf-overdue-table td {
  padding-top: 1.6mm;
  padding-bottom: 1.6mm;
}

.mf-letter-inkasso .mf-summary-wrap {
  margin-bottom: 2mm;
}

.mf-letter-inkasso .mf-summary th,
.mf-letter-inkasso .mf-summary td {
  padding-top: 0.7mm;
  padding-bottom: 0.7mm;
}

.mf-letter-inkasso .mf-summary .mf-grand-total th,
.mf-letter-inkasso .mf-summary .mf-grand-total td {
  padding-top: 1.4mm;
}

.mf-letter-inkasso .mf-payment {
  margin-bottom: 1mm;
  padding-top: 1mm;
  padding-bottom: 0.5mm;
}

.mf-letter-inkasso .mf-payment h2 {
  margin-bottom: 1mm;
}

@media screen {
  .print-format {
    box-sizing: border-box;
    display: flex;
    flex-direction: column;
    min-height: 297mm;
    margin: auto !important;
    padding: 0 !important;
  }

  .mf-screen-header {
    order: 0;
  }

  #header-html,
  #footer-html {
    display: none;
  }

  .mf-letter {
    order: 1;
  }

  .mf-screen-footer {
    order: 2;
    margin-top: auto;
  }
}

@media print {
  .print-format {
    margin: 0 !important;
  }

  .mf-screen-header,
  .mf-screen-footer {
    display: none;
  }
}
""".strip()


PRINT_FORMAT_VALUES = {
    "doc_type": PRINT_FORMAT_DOCTYPE,
    "module": "Moradi Custom",
    "standard": "No",
    "custom_format": 1,
    "disabled": 0,
    "print_format_type": "Jinja",
    "raw_printing": 0,
    "html": HTML,
    "css": CSS,
    "print_format_builder": 0,
    "print_format_builder_beta": 0,
    "default_print_language": "de",
    "font": "Arial",
    "font_size": 10,
    "margin_top": 0,
    "margin_bottom": 0,
    "margin_left": 0,
    "margin_right": 0,
    "page_number": "Hide",
    "pdf_generator": "wkhtmltopdf",
    "print_format_for": "DocType",
}


def ensure_dunning_print_format() -> bool:
    """Create or reconcile the single durable Moradi Dunning print format."""
    if frappe.db.exists("Print Format", PRINT_FORMAT_NAME):
        print_format = frappe.get_doc("Print Format", PRINT_FORMAT_NAME)
        changed = False
        for fieldname, value in PRINT_FORMAT_VALUES.items():
            if print_format.get(fieldname) != value:
                print_format.set(fieldname, value)
                changed = True
        if not changed:
            return False
    else:
        print_format = frappe.new_doc("Print Format")
        print_format.name = PRINT_FORMAT_NAME
        print_format.update(PRINT_FORMAT_VALUES)

    print_format.flags.ignore_permissions = True
    print_format.save()
    frappe.clear_cache(doctype="Print Format")
    return True


def render_pdf_header_html(soup, head, content, styles, html_id, css, path=None):
    """Render this format's wkhtmltopdf page furniture without Frappe's 15 mm inset.

    The default renderer remains untouched for every unrelated print format.
    """
    marker = "mf-managed-header" if html_id == "header-html" else "mf-managed-footer"
    if not content.find(class_=marker):
        from frappe.utils.pdf import pdf_header_html

        return pdf_header_html(soup, head, content, styles, html_id, css, path=path)

    style_html = "".join(str(tag) for tag in styles)
    return f"""<!DOCTYPE html>
<html lang="de">
  <head>
    <meta charset="utf-8">
    {style_html}
    <style>
      html, body {{ margin: 0 !important; padding: 0 !important; border: 0 !important; }}
      .print-format {{ margin: 0 !important; padding: 0 !important; }}
    </style>
  </head>
  <body><div class="print-format">{content}</div></body>
</html>"""
