from __future__ import annotations

import copy
import json


PRINT_FORMAT = "MF Sales Invoice Landscape"
PAGE_VARIANTS = ("firstPage", "oddPage", "evenPage", "lastPage")
HEADER_ELEMENT_ID = "MFHeaderFinal2026"
HEADER_HEIGHT_PROBE_ID = "MFInvoiceHeaderHeightProbe2026"
HEADER_REGION_HEIGHT = 0.5
FOOTER_ANCHOR_ID = "MFFooterTopGold"
PAGE_COUNT_PROBE_ID = "MFInvoicePageCountProbe2026"
PAGE_COUNT_CLASS = "page_info_topage"
CSS_SENTINEL = "MF_INVOICE_FIRST_LAST_PAGE_VISIBILITY_V3"
HEADER_PAGINATION_CSS_SENTINEL = "MF_INVOICE_HEADER_PROBE_PAGINATION_V1"
LEGACY_VISIBILITY_CSS_V1 = """
/* MF_INVOICE_FIRST_LAST_PAGE_VISIBILITY_V1
 * Print Designer 1.6.5 renders one footer container per PDF page when a
 * page_info_topage element is present. The first container is also the last
 * container only for a one-page document, so retain its footer in that case.
 */
#footer-render-container:has(~ #footer-render-container) > #firstPageFooter {
    visibility: hidden !important;
}
""".strip()
LEGACY_VISIBILITY_CSS_V2 = """
/* MF_INVOICE_FIRST_LAST_PAGE_VISIBILITY_V2
 * Print Designer 1.6.5 renders one footer container per PDF page when a
 * page_info_topage element is present. The first container is also the last
 * container only for a one-page document, so retain its footer in that case.
 */
#footer-render-container:has(~ #footer-render-container) > #firstPageFooter {
    visibility: hidden !important;
}
#footer-render-container {
    overflow: hidden !important;
    break-inside: avoid !important;
    break-after: page !important;
    page-break-after: always !important;
}
#footer-render-container:last-of-type {
    break-after: auto !important;
    page-break-after: auto !important;
}
""".strip()
VISIBILITY_CSS = f"""
/* {CSS_SENTINEL}
 * Print Designer 1.6.5 renders one footer container per PDF page when a
 * page_info_topage element is present. The first container is also the last
 * container only for a one-page document, so retain its footer in that case.
 */
#footer-render-container:has(~ #footer-render-container) > #firstPageFooter {{
    visibility: hidden !important;
}}
#footer-render-container {{
    overflow: hidden !important;
    break-inside: avoid !important;
}}
#footer-render-container ~ #footer-render-container {{
    break-before: page !important;
    page-break-before: always !important;
}}
""".strip()
HEADER_PAGINATION_CSS = f"""
/* {HEADER_PAGINATION_CSS_SENTINEL}
 * The invisible subpixel header is rendered as four Print Designer variants.
 * Force each clone onto its own PDF page so the merger can select the matching
 * first/odd/even/last variant without reserving the original artwork height.
 */
#header-render-container {{
    overflow: hidden !important;
    break-inside: avoid !important;
}}
#header-render-container ~ #header-render-container {{
    break-before: page !important;
    page-break-before: always !important;
}}
""".strip()


def _source_children(pages: list[dict]) -> list[dict]:
    for page in pages:
        children = page.get("childrens")
        if isinstance(children, list) and children:
            artwork = copy.deepcopy(children)
            _remove_by_id(artwork, PAGE_COUNT_PROBE_ID)
            return artwork
    raise ValueError("Print Designer header/footer has no source artwork")


def _page_shell(pages: list[dict]) -> dict:
    if not pages:
        raise ValueError("Print Designer header/footer page definition is missing")
    shell = copy.deepcopy(pages[0])
    shell["childrens"] = []
    for variant in PAGE_VARIANTS:
        shell[variant] = False
    return shell


def _editor_variants(pages: list[dict], visible_variants: set[str]) -> list[dict]:
    artwork = _source_children(pages)
    shell = _page_shell(pages)
    result = []
    for variant in PAGE_VARIANTS:
        page = copy.deepcopy(shell)
        page[variant] = True
        page["childrens"] = copy.deepcopy(artwork) if variant in visible_variants else []
        result.append(page)
    return result


def _compiled_artwork(variants: dict) -> list[dict]:
    for variant in PAGE_VARIANTS:
        artwork = variants.get(variant)
        if isinstance(artwork, list) and artwork:
            result = copy.deepcopy(artwork)
            _remove_by_id(result, PAGE_COUNT_PROBE_ID)
            return result
    raise ValueError("Compiled Print Designer header/footer has no source artwork")


def _compiled_variants(variants: dict, visible_variants: set[str]) -> dict:
    artwork = _compiled_artwork(variants)
    return {
        variant: copy.deepcopy(artwork) if variant in visible_variants else []
        for variant in PAGE_VARIANTS
    }


def _contains_id(node, element_id: str) -> bool:
    if isinstance(node, dict):
        if node.get("id") == element_id:
            return True
        return any(_contains_id(value, element_id) for value in node.values())
    if isinstance(node, list):
        return any(_contains_id(value, element_id) for value in node)
    return False


def _editor_header_artwork(
    editor_header: list[dict], editor_body: list[dict]
) -> list[dict]:
    for page in editor_header:
        children = page.get("childrens")
        if isinstance(children, list) and _contains_id(children, HEADER_ELEMENT_ID):
            return copy.deepcopy(children)
    return _body_header_artwork(editor_body)


def _compiled_header_artwork(header: dict, body: list[dict]) -> list[dict]:
    for variant in PAGE_VARIANTS:
        artwork = header.get(variant)
        if isinstance(artwork, list) and _contains_id(artwork, HEADER_ELEMENT_ID):
            return copy.deepcopy(artwork)
    return _body_header_artwork(body)


def _body_header_artwork(body: list[dict]) -> list[dict]:
    for page in body:
        children = page.get("childrens")
        if not isinstance(children, list):
            continue
        artwork = [child for child in children if _contains_id(child, HEADER_ELEMENT_ID)]
        if artwork:
            return copy.deepcopy(artwork)
    raise ValueError(f"Could not locate existing header element {HEADER_ELEMENT_ID!r}")


def _header_height_probe() -> dict:
    # Print Designer's PDF merger needs a header PDF to restore the footer
    # height to the physical page. Keep a subpixel invisible header so the
    # page remains A4 landscape while continuation pages reclaim the artwork's
    # full 170px height.
    return {
        "id": HEADER_HEIGHT_PROBE_ID,
        "type": "rectangle",
        "isDraggable": False,
        "isResizable": False,
        "isDropZone": False,
        "startX": 0,
        "startY": 0,
        "pageX": 0,
        "pageY": 0,
        "width": HEADER_REGION_HEIGHT,
        "height": HEADER_REGION_HEIGHT,
        "styleEditMode": "main",
        "style": {"visibility": "hidden"},
        "classes": [],
        "heightType": "fixed",
        "isElementOverlapping": False,
        "childrens": [],
    }


def _probe_editor_variants(pages: list[dict]) -> list[dict]:
    shell = _page_shell(pages)
    result = []
    for variant in PAGE_VARIANTS:
        page = copy.deepcopy(shell)
        page[variant] = True
        page["childrens"] = [_header_height_probe()]
        result.append(page)
    return result


def _prepend_header_to_body(body: list[dict], artwork: list[dict]) -> None:
    if not body or not isinstance(body[0].get("childrens"), list):
        raise ValueError("Print Designer body page definition is missing")
    children = body[0]["childrens"]
    children[:] = [
        child for child in children if not _contains_id(child, HEADER_ELEMENT_ID)
    ]
    children[0:0] = copy.deepcopy(artwork)


def _find_children_with_id(node, element_id: str) -> list[dict] | None:
    if isinstance(node, dict):
        children = node.get("childrens")
        if isinstance(children, list) and any(
            isinstance(child, dict) and child.get("id") == element_id for child in children
        ):
            return children
        for value in node.values():
            if found := _find_children_with_id(value, element_id):
                return found
    elif isinstance(node, list):
        if any(isinstance(child, dict) and child.get("id") == element_id for child in node):
            return node
        for value in node:
            if found := _find_children_with_id(value, element_id):
                return found
    return None


def _remove_by_id(node, element_id: str) -> None:
    if isinstance(node, dict):
        for value in node.values():
            _remove_by_id(value, element_id)
    elif isinstance(node, list):
        node[:] = [
            value
            for value in node
            if not (isinstance(value, dict) and value.get("id") == element_id)
        ]
        for value in node:
            _remove_by_id(value, element_id)


def _page_count_probe() -> dict:
    # Print Designer detects this standard class before pagination. A hidden
    # rectangle is used so update_page_no can set textContent without changing
    # or exposing any footer text.
    return {
        "id": PAGE_COUNT_PROBE_ID,
        "type": "rectangle",
        "isDraggable": False,
        "isResizable": False,
        "isDropZone": False,
        "startX": 0,
        "startY": 0,
        "pageX": 0,
        "pageY": 0,
        "width": 0,
        "height": 0,
        "styleEditMode": "main",
        "style": {"display": "none"},
        "classes": [PAGE_COUNT_CLASS],
        "heightType": "fixed",
        "isElementOverlapping": False,
        "childrens": [],
    }


def _add_page_count_probe(footer_artwork: list[dict]) -> None:
    children = _find_children_with_id(footer_artwork, FOOTER_ANCHOR_ID)
    if children is None:
        raise ValueError(f"Could not locate existing footer element {FOOTER_ANCHOR_ID!r}")
    children[:] = [child for child in children if child.get("id") != PAGE_COUNT_PROBE_ID]
    children.append(_page_count_probe())


def patch_page_visibility(
    editor_header: list[dict],
    editor_body: list[dict],
    editor_footer: list[dict],
    compiled_layout: dict,
    settings: dict,
    css: str | None,
) -> tuple[bool, str]:
    original = copy.deepcopy(
        (
            editor_header,
            editor_body,
            editor_footer,
            compiled_layout,
            settings,
            css or "",
        )
    )

    editor_header_artwork = _editor_header_artwork(editor_header, editor_body)
    editor_header[:] = _probe_editor_variants(editor_header)
    _prepend_header_to_body(editor_body, editor_header_artwork)
    editor_footer[:] = _editor_variants(editor_footer, {"firstPage", "lastPage"})

    header = compiled_layout.get("header")
    body = compiled_layout.get("body")
    footer = compiled_layout.get("footer")
    if (
        not isinstance(header, dict)
        or not isinstance(body, list)
        or not isinstance(footer, dict)
    ):
        raise ValueError("Compiled Print Designer header/body/footer schema is unexpected")
    compiled_header_artwork = _compiled_header_artwork(header, body)
    compiled_layout["header"] = {
        variant: [_header_height_probe()] for variant in PAGE_VARIANTS
    }
    _prepend_header_to_body(body, compiled_header_artwork)
    compiled_layout["footer"] = _compiled_variants(footer, {"firstPage", "lastPage"})

    page_settings = settings.get("page")
    if not isinstance(page_settings, dict):
        raise ValueError("Print Designer page settings schema is unexpected")
    page_settings["headerHeight"] = HEADER_REGION_HEIGHT
    page_settings["headerHeightWithMargin"] = (
        HEADER_REGION_HEIGHT + page_settings.get("marginTop", 0)
    )

    _add_page_count_probe(editor_footer[0]["childrens"])
    _add_page_count_probe(compiled_layout["footer"]["firstPage"])

    updated_css = css or ""
    for legacy_css in (LEGACY_VISIBILITY_CSS_V1, LEGACY_VISIBILITY_CSS_V2):
        updated_css = updated_css.replace(legacy_css, "")
    if CSS_SENTINEL not in updated_css:
        updated_css = f"{updated_css.rstrip()}\n{VISIBILITY_CSS}\n"
    if HEADER_PAGINATION_CSS_SENTINEL not in updated_css:
        updated_css = f"{updated_css.rstrip()}\n{HEADER_PAGINATION_CSS}\n"

    changed = (
        editor_header,
        editor_body,
        editor_footer,
        compiled_layout,
        settings,
        updated_css,
    ) != original
    return changed, updated_css


def ensure_invoice_page_visibility() -> bool:
    import frappe

    if not frappe.db.exists("Print Format", PRINT_FORMAT):
        frappe.logger("moradi_custom.invoice_page_visibility").warning(
            "Print Designer format %s is not installed; page visibility patch skipped",
            PRINT_FORMAT,
        )
        return False

    print_format = frappe.get_doc("Print Format", PRINT_FORMAT)
    if not print_format.print_designer:
        frappe.logger("moradi_custom.invoice_page_visibility").warning(
            "Print format %s is not a Print Designer format; page visibility patch skipped",
            PRINT_FORMAT,
        )
        return False

    editor_header = json.loads(print_format.print_designer_header)
    editor_body = json.loads(print_format.print_designer_body)
    editor_footer = json.loads(print_format.print_designer_footer)
    compiled_layout = json.loads(print_format.print_designer_print_format)
    settings = json.loads(print_format.print_designer_settings)
    changed, css = patch_page_visibility(
        editor_header,
        editor_body,
        editor_footer,
        compiled_layout,
        settings,
        print_format.css,
    )
    if not changed:
        return False

    values = {
        "print_designer_header": json.dumps(
            editor_header, ensure_ascii=False, separators=(",", ":")
        ),
        "print_designer_body": json.dumps(
            editor_body, ensure_ascii=False, separators=(",", ":")
        ),
        "print_designer_footer": json.dumps(
            editor_footer, ensure_ascii=False, separators=(",", ":")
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
