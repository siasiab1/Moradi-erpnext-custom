from __future__ import annotations

import copy
import json

PRINT_FORMAT = "MF Sales Invoice Landscape"
TOTALS_ELEMENT_ID = "MFTotalsBlock2026"
QR_ELEMENT_ID = "MFEPCPaymentQR2026"
CAPTION_ELEMENT_ID = "MFEPCPaymentQRCaption2026"
CAPTION_TEXT_ELEMENT_ID = "MFEPCPaymentQRCaptionText2026"
QR_SIZE_PX = 121.0  # 32.01 mm at the Print Designer 96 DPI canvas.


def _find_by_id(node, element_id: str):
    if isinstance(node, dict):
        if node.get("id") == element_id:
            return node
        for value in node.values():
            found = _find_by_id(value, element_id)
            if found:
                return found
    elif isinstance(node, list):
        for value in node:
            found = _find_by_id(value, element_id)
            if found:
                return found
    return None


def _find_parent_with_child(node, child_id: str):
    if isinstance(node, dict):
        children = node.get("childrens")
        if isinstance(children, list) and any(child.get("id") == child_id for child in children):
            return node
        for value in node.values():
            found = _find_parent_with_child(value, child_id)
            if found:
                return found
    elif isinstance(node, list):
        for value in node:
            found = _find_parent_with_child(value, child_id)
            if found:
                return found
    return None


def _image_element(*, start_x: float, start_y: float) -> dict:
    return {
        "id": QR_ELEMENT_ID,
        "type": "image",
        "isDraggable": True,
        "isResizable": True,
        "isDropZone": False,
        "isDynamic": True,
        "image": {
            "name": "Sales Invoice-custom_epc_payment_qr",
            "doctype": "Sales Invoice",
            "parent": "Sales Invoice",
            "fieldname": "custom_epc_payment_qr",
            "fieldtype": "Attach Image",
            "label": "EPC Payment QR",
            "parentField": "",
            "value": "",
            "file_name": "",
            "file_url": "",
            "modified": "",
        },
        "imageFit": "contain",
        "startX": start_x,
        "startY": start_y,
        "pageX": start_x,
        "pageY": start_y,
        "width": QR_SIZE_PX,
        "height": QR_SIZE_PX,
        "styleEditMode": "main",
        "style": {"backgroundColor": "#FFFFFF", "breakInside": "avoid"},
        "classes": [],
        "heightType": "fixed",
        "isElementOverlapping": False,
    }


def _caption_element(*, start_x: float, start_y: float) -> dict:
    return {
        "id": CAPTION_ELEMENT_ID,
        "type": "rectangle",
        "isDraggable": True,
        "isResizable": True,
        "isDropZone": True,
        "startX": start_x,
        "startY": start_y,
        "pageX": start_x,
        "pageY": start_y,
        "width": QR_SIZE_PX,
        "height": 20.0,
        "styleEditMode": "main",
        "style": {
            "border": "none",
            "borderWidth": "0px",
            "backgroundColor": "#FFFFFF",
            "breakInside": "avoid",
        },
        "classes": [],
        "heightType": "fixed",
        "isElementOverlapping": False,
        "childrens": [
            {
                "id": CAPTION_TEXT_ELEMENT_ID,
                "type": "text",
                "content": "{% if doc.custom_epc_payment_qr %}Zahlen mit Code{% endif %}",
                "contenteditable": False,
                "isDynamic": False,
                "isFixedSize": True,
                "isDraggable": False,
                "isResizable": False,
                "isDropZone": False,
                "parseJinja": True,
                "startX": 0.0,
                "startY": 0.0,
                "pageX": start_x,
                "pageY": start_y,
                "width": QR_SIZE_PX,
                "height": 20.0,
                "styleEditMode": "main",
                "labelDisplayStyle": "standard",
                "style": {
                    "fontSize": "11px",
                    "fontWeight": 600,
                    "lineHeight": 1.2,
                    "color": "#202A27",
                    "textAlign": "center",
                    "backgroundColor": "#FFFFFF",
                    "breakInside": "avoid",
                },
                "classes": [],
                "heightType": "fixed",
                "isElementOverlapping": False,
            }
        ],
    }


def _upsert(children: list[dict], element: dict) -> bool:
    for index, current in enumerate(children):
        if current.get("id") == element["id"]:
            if current != element:
                children[index] = element
                return True
            return False
    children.append(element)
    return True


def patch_template_data(editor_body: dict, compiled_layout: dict) -> bool:
    editor_totals = _find_by_id(editor_body, TOTALS_ELEMENT_ID)
    editor_parent = _find_parent_with_child(editor_body, TOTALS_ELEMENT_ID)
    compiled_parent = _find_parent_with_child(compiled_layout.get("body", []), TOTALS_ELEMENT_ID)
    compiled_totals = _find_by_id(compiled_parent, TOTALS_ELEMENT_ID) if compiled_parent else None
    if not editor_totals or not editor_parent or not compiled_parent or not compiled_totals:
        raise ValueError(f"Could not locate existing totals element {TOTALS_ELEMENT_ID!r}")

    editor_children = editor_parent.get("childrens")
    compiled_children = compiled_parent.get("childrens")
    if not isinstance(editor_children, list) or not isinstance(compiled_children, list):
        raise ValueError("Print Designer summary containers have an unexpected shape")

    summary_width = float(compiled_parent.get("width") or 0)
    if summary_width < QR_SIZE_PX:
        raise ValueError("Print Designer summary container is too narrow for the EPC QR")

    centered_x = (summary_width - QR_SIZE_PX) / 2
    editor_y = float(editor_totals["startY"])
    compiled_y = float(compiled_totals["startY"])

    changed = False
    for children, x, y in (
        (editor_children, centered_x, editor_y),
        (compiled_children, centered_x, compiled_y),
    ):
        changed |= _upsert(children, _image_element(start_x=x, start_y=y))
        changed |= _upsert(children, _caption_element(start_x=x, start_y=y + QR_SIZE_PX + 3.0))
    return changed


def ensure_print_designer_template() -> bool:
    import frappe

    if not frappe.db.exists("Print Format", PRINT_FORMAT):
        frappe.logger("moradi_custom.payment_qr").warning(
            "Print Designer format %s is not installed; EPC QR template patch skipped", PRINT_FORMAT
        )
        return False

    print_format = frappe.get_doc("Print Format", PRINT_FORMAT)
    if not print_format.print_designer:
        frappe.logger("moradi_custom.payment_qr").warning(
            "Print format %s is not a Print Designer format; EPC QR template patch skipped", PRINT_FORMAT
        )
        return False

    editor_body = json.loads(print_format.print_designer_body)
    compiled_layout = json.loads(print_format.print_designer_print_format)
    original_editor = copy.deepcopy(editor_body)
    original_compiled = copy.deepcopy(compiled_layout)
    if not patch_template_data(editor_body, compiled_layout):
        return False
    if editor_body == original_editor and compiled_layout == original_compiled:
        return False

    print_format.db_set(
        "print_designer_body", json.dumps(editor_body, ensure_ascii=False, separators=(",", ":"))
    )
    print_format.db_set(
        "print_designer_print_format",
        json.dumps(compiled_layout, ensure_ascii=False, separators=(",", ":")),
    )
    return True
