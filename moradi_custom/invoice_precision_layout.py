from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path


PRINT_FORMAT = "MF Sales Invoice Landscape"
CUSTOMER_ELEMENT_ID = "lKYrdtTGiP"
CUSTOMER_ADDRESS_FIELD = "MFInfoCustomerAddress2026"
CUSTOMER_TAX_FIELD = "MFInfoMetaRow32026"
META_TAX_SPACER_FIELD = "MFInfoMetaRow3Spacer2026"
CUSTOMER_TAX_INLINE_MARKER = 'data-mf-customer-tax-id="v1"'
META_ELEMENT_ID = "MFMeta2026"
HEADER_ELEMENT_ID = "MFHeaderFinal2026"
ITEMS_TABLE_ELEMENT_ID = "rMNLvdXAIH"
HEADER_ASSET_FILENAME = "Moradi_Header_MF_Sales_Invoice_Landscape_logo_centered.png"
HEADER_ASSET_SHA256 = "90c1cbac48c4e210e6edd6261d4cc6e4127df02bc0a844f609741b07d5bfecc1"
HEADER_ASSET_CONTENT_HASH = "91502e6eb021efee2702c9492d98eb01"
HEADER_ASSET_PATH = Path(__file__).resolve().parent / "public" / "images" / HEADER_ASSET_FILENAME
CUSTOMER_MINIMUM_HEIGHT = 88.0
CONTINUATION_SPACING_PX = 17.0
PREVIOUS_CONTINUATION_SPACING_PX = 18.8976377953
INTERMEDIATE_CONTINUATION_SPACING_PX = 18.0
LEGACY_CSS_SENTINEL = "MF_INVOICE_CONTINUATION_TOP_SPACING_V1"
LEGACY_V2_CSS_SENTINEL = "MF_INVOICE_CONTINUATION_TOP_SPACING_V2"
LEGACY_V3_CSS_SENTINEL = "MF_INVOICE_CONTINUATION_TOP_SPACING_V3"
LEGACY_V4_CSS_SENTINEL = "MF_INVOICE_CONTINUATION_TOP_SPACING_V4"
LEGACY_V5_CSS_SENTINEL = "MF_INVOICE_CONTINUATION_TOP_SPACING_V5"
LEGACY_V6_CSS_SENTINEL = "MF_INVOICE_CONTINUATION_TOP_SPACING_V6"
CSS_SENTINEL = "MF_INVOICE_CONTINUATION_TOP_SPACING_V7"

LEGACY_CONTINUATION_SPACING_CSS = f"""
/* {LEGACY_CSS_SENTINEL}
 * The body is a named page sequence: the first page keeps its established
 * geometry, while continuation pages receive 5 mm of top breathing room.
 */
@media print {{
    #body-render-container {{
        page: mf-invoice-body;
    }}
    @page mf-invoice-body {{
        size: 297mm 210mm;
        margin: 5mm 0 0 0;
    }}
    @page mf-invoice-body:first {{
        margin: 0;
    }}
}}
""".strip()

LEGACY_V6_CONTINUATION_SPACING_CSS = f"""
/* {LEGACY_V6_CSS_SENTINEL}
 * Chromium repeats the table header on continuation pages. This 5 mm spacer
 * repeats with that header; the first table is offset upward by the same
 * amount in the saved layout so page 1 remains visually unchanged.
 */
@media print {{
    .printTable > thead::before {{
        content: "";
        display: table-row;
        height: 17px;
        line-height: 0;
    }}
    .printTable > thead > tr > th {{
        padding-top: 11px !important;
        padding-bottom: 9px !important;
    }}
}}
""".strip()

CONTINUATION_SPACING_CSS = LEGACY_V6_CONTINUATION_SPACING_CSS.replace(
    LEGACY_V6_CSS_SENTINEL, CSS_SENTINEL
).replace(
    """    .printTable > thead > tr > th {
        padding-top: 11px !important;
        padding-bottom: 9px !important;
    }
""",
    """    .printTable > thead > tr > th {
        padding-top: 11px !important;
        padding-bottom: 9px !important;
    }
    .printTable > tbody > tr > td {
        padding-top: 8.75px !important;
        padding-bottom: 8.75px !important;
    }
""",
)

LEGACY_V2_CONTINUATION_SPACING_CSS = LEGACY_V6_CONTINUATION_SPACING_CSS.replace(
    LEGACY_V6_CSS_SENTINEL, LEGACY_V2_CSS_SENTINEL
).replace("height: 17px", "height: 5mm")
LEGACY_V3_CONTINUATION_SPACING_CSS = LEGACY_V6_CONTINUATION_SPACING_CSS.replace(
    LEGACY_V6_CSS_SENTINEL, LEGACY_V3_CSS_SENTINEL
).replace("height: 17px", "height: 5mm")
LEGACY_V4_CONTINUATION_SPACING_CSS = LEGACY_V6_CONTINUATION_SPACING_CSS.replace(
    LEGACY_V6_CSS_SENTINEL, LEGACY_V4_CSS_SENTINEL
).replace("height: 17px", "height: 18px")
LEGACY_V5_CONTINUATION_SPACING_CSS = LEGACY_V6_CONTINUATION_SPACING_CSS.replace(
    LEGACY_V6_CSS_SENTINEL, LEGACY_V5_CSS_SENTINEL
).replace(
    """    .printTable > thead > tr > th {
        padding-top: 11px !important;
        padding-bottom: 9px !important;
    }
""",
    "",
)

TOTALS_JINJA = r"""
{% set totals = namespace(vat_total=0) %}

{# MF_TOTALS_HTML_DYNAMIC_TAX_V2 #}
{% set totals_html %}
<table data-mf-totals="v2" style="width:100%;border-collapse:collapse;font-family:Inter,Arial,sans-serif;font-size:11px;line-height:1.25;color:#1F3D34;background:#FFFFFF;">
  <tr style="border-bottom:1px solid #E5E5E5;"><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:6px 10px;font-weight:600;text-align:left;">Subtotal</td><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:6px 10px;font-weight:600;text-align:right;white-space:nowrap;">{{ doc.get_formatted("net_total") or "€ 0.00" }}</td></tr>
  {% if frappe.utils.flt(doc.custom_shipping_cost or 0) > 0 %}
  <tr style="border-bottom:1px solid #E5E5E5;"><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:6px 10px;font-weight:400;text-align:left;">Shipping Cost</td><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:6px 10px;font-weight:400;text-align:right;white-space:nowrap;">{{ doc.get_formatted("custom_shipping_cost") }}</td></tr>
  {% endif %}
  {% for tax in doc.taxes %}
    {% set tax_amount = frappe.utils.flt(tax.tax_amount or 0) %}
    {% if tax_amount != 0 %}
      {% set rate_ns = namespace(value=frappe.utils.flt(tax.rate or 0)) %}
      {% if rate_ns.value == 0 %}
        {% set account_name = tax.account_head or "" %}
        {% set account_name_without_code = account_name.split(" - ", 1)[-1] %}
        {% for item in doc.items %}
          {% set item_rates = json.loads(item.item_tax_rate or "{}") %}
          {% if rate_ns.value == 0 and account_name in item_rates and frappe.utils.flt(item_rates[account_name]) != 0 %}
            {% set rate_ns.value = frappe.utils.flt(item_rates[account_name]) %}
          {% elif rate_ns.value == 0 and account_name_without_code in item_rates and frappe.utils.flt(item_rates[account_name_without_code]) != 0 %}
            {% set rate_ns.value = frappe.utils.flt(item_rates[account_name_without_code]) %}
          {% endif %}
        {% endfor %}
      {% endif %}
      {% set totals.vat_total = totals.vat_total + tax_amount %}
      {% if rate_ns.value != 0 %}
        {% set rate_label = ("%.6f"|format(rate_ns.value)).rstrip("0").rstrip(".").replace(".", ",") %}
        {% set tax_label = "USt " ~ rate_label ~ "%" %}
      {% else %}
        {% set tax_label = tax.description or tax.account_head or "USt" %}
      {% endif %}
  <tr style="border-bottom:1px solid #E5E5E5;"><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:6px 10px;font-weight:400;text-align:left;">{{ tax_label }}</td><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:6px 10px;font-weight:400;text-align:right;white-space:nowrap;">&euro;&nbsp;{{ "%.2f"|format(tax_amount) }}</td></tr>
    {% endif %}
  {% endfor %}
  <tr style="background:#F7F5F0;border-bottom:2px solid #C9A76A;"><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:6px 10px;font-weight:600;text-align:left;">Total VAT</td><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:6px 10px;font-weight:600;text-align:right;white-space:nowrap;">&euro;&nbsp;{{ "%.2f"|format(totals.vat_total) }}</td></tr>
  <tr style="background:#1F3D34;color:#FFFFFF !important;"><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:8px 10px;font-size:12px;font-weight:700;text-align:left;color:#FFFFFF !important;">GRAND TOTAL</td><td style="border-left:none !important;border-right:none !important;border-top:none !important;border-bottom:none !important;padding:8px 10px;font-size:12px;font-weight:700;text-align:right;white-space:nowrap;color:#FFFFFF !important;">{{ doc.get_formatted("grand_total") or "€ 0.00" }}</td></tr>
</table>
{% endset %}

{% set send_to_jinja = {
    "vat_total": totals.vat_total,
    "totals_html": totals_html
} %}
""".strip()


def _find_nodes_by_id(node, element_id: str) -> list[dict]:
    found: list[dict] = []
    if isinstance(node, dict):
        if node.get("id") == element_id:
            found.append(node)
        for value in node.values():
            found.extend(_find_nodes_by_id(value, element_id))
    elif isinstance(node, list):
        for value in node:
            found.extend(_find_nodes_by_id(value, element_id))
    return found


def _relocate_customer_tax_id(layout) -> None:
    customer_nodes = _find_nodes_by_id(layout, CUSTOMER_ELEMENT_ID)
    meta_nodes = _find_nodes_by_id(layout, META_ELEMENT_ID)
    if len(customer_nodes) != 1 or len(meta_nodes) != 1:
        raise ValueError("Customer or metadata element geometry is unexpected")

    customer = customer_nodes[0]
    meta = meta_nodes[0]
    customer_content = customer.get("dynamicContent")
    meta_content = meta.get("dynamicContent")
    if not isinstance(customer_content, list) or not isinstance(meta_content, list):
        raise ValueError("Customer or metadata dynamic content is missing")

    address_indexes = [
        index
        for index, row in enumerate(customer_content)
        if row.get("fieldname") == CUSTOMER_ADDRESS_FIELD
    ]
    if address_indexes != [1]:
        raise ValueError("Customer address row geometry is unexpected")
    address_row = customer_content[address_indexes[0]]
    address_value = address_row.get("value")
    if not isinstance(address_value, str):
        raise ValueError("Customer address value is missing")

    matching = [
        row
        for row in customer_content + meta_content
        if isinstance(row, dict) and row.get("fieldname") == CUSTOMER_TAX_FIELD
    ]
    if len(matching) == 1:
        tax_row = copy.deepcopy(matching[0])
    elif len(matching) == 0 and CUSTOMER_TAX_INLINE_MARKER in address_value:
        tax_row = None
    else:
        raise ValueError("KD.USt-IdNr source row is missing or duplicated")

    customer_content[:] = [
        row for row in customer_content if row.get("fieldname") != CUSTOMER_TAX_FIELD
    ]
    meta_content[:] = [
        row
        for row in meta_content
        if row.get("fieldname") not in (CUSTOMER_TAX_FIELD, META_TAX_SPACER_FIELD)
    ]
    if len(meta_content) != 5:
        raise ValueError("Right-side metadata rows are unexpected")
    if tax_row is not None:
        tax_value = tax_row.get("value")
        if not isinstance(tax_value, str) or not tax_value:
            raise ValueError("KD.USt-IdNr value is missing")
        tax_value = tax_value.replace(
            "display:inline-block;width:105px;",
            "display:inline-block;width:auto;margin-right:6px;",
        )
        address_row["value"] = (
            f'{address_value}<span {CUSTOMER_TAX_INLINE_MARKER} '
            f'style="display:block;margin-top:-14px;">{tax_value}</span>'
        )
    else:
        address_row["value"] = address_value.replace(
            'style="display:block;margin-top:0;"',
            'style="display:block;margin-top:-14px;"',
        ).replace(
            "display:inline-block;width:105px;",
            "display:inline-block;width:auto;margin-right:6px;",
        )
    customer["height"] = max(float(customer.get("height") or 0), CUSTOMER_MINIMUM_HEIGHT)


def _replace_header_asset(layout, header_image: dict) -> None:
    header_nodes = _find_nodes_by_id(layout, HEADER_ELEMENT_ID)
    if len(header_nodes) != 1:
        raise ValueError("Composite Header image is missing or duplicated")
    header_nodes[0]["image"] = copy.deepcopy(header_image)


def _shift_first_page_table(layout, delta: float) -> None:
    table_nodes = _find_nodes_by_id(layout, ITEMS_TABLE_ELEMENT_ID)
    if len(table_nodes) != 1:
        raise ValueError("Items table is missing or duplicated")
    table = table_nodes[0]
    if not isinstance(table.get("startY"), (int, float)):
        raise ValueError("Items table startY geometry is missing")
    table["startY"] += delta


def patch_precision_layout(
    editor_body: list[dict],
    compiled_layout: dict,
    settings: dict,
    css: str | None,
    header_image: dict,
) -> tuple[bool, str]:
    original = copy.deepcopy((editor_body, compiled_layout, settings, css or ""))
    compiled_body = compiled_layout.get("body")
    if not isinstance(compiled_body, list):
        raise ValueError("Compiled Print Designer body schema is unexpected")

    current_css = css or ""
    already_compensated = CSS_SENTINEL in current_css
    compensated_with_v2 = LEGACY_V2_CSS_SENTINEL in current_css
    compensated_with_v3 = LEGACY_V3_CSS_SENTINEL in current_css
    compensated_with_v4 = LEGACY_V4_CSS_SENTINEL in current_css
    compensated_with_v5 = LEGACY_V5_CSS_SENTINEL in current_css
    compensated_with_v6 = LEGACY_V6_CSS_SENTINEL in current_css
    _relocate_customer_tax_id(editor_body)
    _relocate_customer_tax_id(compiled_body)
    _replace_header_asset(editor_body, header_image)
    _replace_header_asset(compiled_body, header_image)
    if not already_compensated:
        if compensated_with_v2:
            delta = PREVIOUS_CONTINUATION_SPACING_PX - CONTINUATION_SPACING_PX
        elif compensated_with_v3 or compensated_with_v4:
            delta = INTERMEDIATE_CONTINUATION_SPACING_PX - CONTINUATION_SPACING_PX
        elif compensated_with_v5 or compensated_with_v6:
            delta = 0
        else:
            delta = -CONTINUATION_SPACING_PX
        _shift_first_page_table(editor_body, delta)
        _shift_first_page_table(compiled_body, delta)
    settings["userProvidedJinja"] = TOTALS_JINJA

    updated_css = current_css.replace(LEGACY_CONTINUATION_SPACING_CSS, "").replace(
        LEGACY_V2_CONTINUATION_SPACING_CSS, ""
    ).replace(LEGACY_V3_CONTINUATION_SPACING_CSS, "").replace(
        LEGACY_V4_CONTINUATION_SPACING_CSS, ""
    ).replace(
        LEGACY_V5_CONTINUATION_SPACING_CSS, ""
    ).replace(
        LEGACY_V6_CONTINUATION_SPACING_CSS, ""
    )
    if CSS_SENTINEL not in updated_css:
        updated_css = f"{updated_css.rstrip()}\n{CONTINUATION_SPACING_CSS}\n"
    changed = (editor_body, compiled_layout, settings, updated_css) != original
    return changed, updated_css


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _ensure_header_file() -> dict:
    import frappe
    from frappe.utils.file_manager import save_file

    if _sha256(HEADER_ASSET_PATH) != HEADER_ASSET_SHA256:
        raise ValueError("Packaged corrected Header asset has an unexpected SHA-256")

    matching_files = frappe.get_all(
        "File",
        filters={"content_hash": HEADER_ASSET_CONTENT_HASH, "is_private": 0},
        fields=["name"],
        order_by="creation asc",
        limit=1,
    )
    if matching_files:
        file_doc = frappe.get_doc("File", matching_files[0].name)
        if _sha256(Path(file_doc.get_full_path())) != HEADER_ASSET_SHA256:
            raise ValueError("Existing corrected Header filename has different content")
    else:
        file_doc = save_file(
            HEADER_ASSET_FILENAME,
            HEADER_ASSET_PATH.read_bytes(),
            None,
            None,
            is_private=0,
        )

    return {
        "name": file_doc.name,
        "file_name": file_doc.file_name,
        "file_url": file_doc.file_url,
        "modified": str(file_doc.modified),
    }


def ensure_invoice_precision_layout() -> bool:
    import frappe

    if not frappe.db.exists("Print Format", PRINT_FORMAT):
        frappe.logger("moradi_custom.invoice_precision_layout").warning(
            "Print Designer format %s is not installed; precision patch skipped",
            PRINT_FORMAT,
        )
        return False

    print_format = frappe.get_doc("Print Format", PRINT_FORMAT)
    if not print_format.print_designer:
        frappe.logger("moradi_custom.invoice_precision_layout").warning(
            "Print format %s is not a Print Designer format; precision patch skipped",
            PRINT_FORMAT,
        )
        return False

    header_image = _ensure_header_file()
    editor_body = json.loads(print_format.print_designer_body)
    compiled_layout = json.loads(print_format.print_designer_print_format)
    settings = json.loads(print_format.print_designer_settings)
    changed, css = patch_precision_layout(
        editor_body,
        compiled_layout,
        settings,
        print_format.css,
        header_image,
    )
    if not changed:
        return False

    values = {
        "print_designer_body": json.dumps(
            editor_body, ensure_ascii=False, separators=(",", ":")
        ),
        "print_designer_print_format": json.dumps(
            compiled_layout, ensure_ascii=False, separators=(",", ":")
        ),
        "print_designer_settings": json.dumps(
            settings, ensure_ascii=False, separators=(",", ":")
        ),
        "css": css,
    }
    frappe.db.set_value("Print Format", PRINT_FORMAT, values, update_modified=False)
    frappe.clear_cache(doctype="Print Format")
    return True
