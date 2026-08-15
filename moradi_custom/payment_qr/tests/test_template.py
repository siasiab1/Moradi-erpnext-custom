from __future__ import annotations

import json
import unittest
from pathlib import Path

from moradi_custom.payment_qr.template import (
    CAPTION_ELEMENT_ID,
    CAPTION_HEIGHT_PX,
    FOOTER_CLEARANCE_PX,
    QR_ELEMENT_ID,
    QR_CAPTION_GAP_PX,
    QR_SIZE_PX,
    patch_template_data,
)


class TestTemplatePatch(unittest.TestCase):
    def test_template_patch_is_minimal_and_idempotent(self):
        fixture = Path(__file__).with_name("template_sample.json")
        data = json.loads(fixture.read_text(encoding="utf-8"))
        editor = data["editor"]
        compiled = data["compiled"]
        settings = data["settings"]
        self.assertTrue(patch_template_data(editor, compiled, settings))
        self.assertFalse(patch_template_data(editor, compiled, settings))
        serialized = json.dumps({"editor": editor, "compiled": compiled})
        self.assertEqual(serialized.count(QR_ELEMENT_ID), 2)
        self.assertEqual(serialized.count(CAPTION_ELEMENT_ID), 2)
        self.assertIn("Zahlen mit Code", serialized)
        for tree in (editor, compiled):
            self.assertNotIn('"style": "@{', json.dumps(tree))
            qr = _find(tree, QR_ELEMENT_ID)
            caption = _find(tree, CAPTION_ELEMENT_ID)
            expected_x = (1122.5 - QR_SIZE_PX) / 2
            self.assertAlmostEqual(qr["startX"], expected_x)
            self.assertAlmostEqual(caption["startX"], expected_x)
            self.assertEqual(caption["type"], "rectangle")
            self.assertEqual(caption["heightType"], "fixed")
            self.assertEqual(caption["childrens"][0]["startX"], 0.0)

        editor_qr = _find(editor, QR_ELEMENT_ID)
        expected_editor_y = 793.7 - 75.6 - FOOTER_CLEARANCE_PX - (
            QR_SIZE_PX + QR_CAPTION_GAP_PX + CAPTION_HEIGHT_PX
        )
        self.assertAlmostEqual(editor_qr["startY"], expected_editor_y)

        compiled_qr_parent = _find_parent(compiled, QR_ELEMENT_ID)
        compiled_qr = _find(compiled, QR_ELEMENT_ID)
        compiled_caption = _find(compiled, CAPTION_ELEMENT_ID)
        self.assertEqual(compiled_qr_parent["id"], "SummaryContainer")
        expected_compiled_y = 4.7 + 162.5 - (
            QR_SIZE_PX + QR_CAPTION_GAP_PX + CAPTION_HEIGHT_PX + FOOTER_CLEARANCE_PX
        )
        self.assertAlmostEqual(compiled_qr["startY"], expected_compiled_y)
        self.assertAlmostEqual(
            compiled_caption["startY"],
            expected_compiled_y + QR_SIZE_PX + QR_CAPTION_GAP_PX,
        )
        self.assertEqual(compiled_qr_parent["heightType"], "auto-min-height")
        self.assertNotIn("overflow", compiled_qr_parent["style"])
        self.assertEqual(compiled_qr["style"]["top"], "auto")
        self.assertEqual(
            compiled_qr["style"]["bottom"],
            f"{FOOTER_CLEARANCE_PX + CAPTION_HEIGHT_PX + QR_CAPTION_GAP_PX}px",
        )
        self.assertEqual(compiled_caption["style"]["top"], "auto")
        self.assertEqual(compiled_caption["style"]["bottom"], f"{FOOTER_CLEARANCE_PX}px")
        body_children = compiled["body"][0]["childrens"]
        self.assertEqual([child["id"] for child in body_children], ["SummaryContainer"])


def _find(node, element_id):
    if isinstance(node, dict):
        if node.get("id") == element_id:
            return node
        for value in node.values():
            if found := _find(value, element_id):
                return found
    elif isinstance(node, list):
        for value in node:
            if found := _find(value, element_id):
                return found
    return None


def _find_parent(node, element_id):
    if isinstance(node, dict):
        children = node.get("childrens")
        if isinstance(children, list) and any(child.get("id") == element_id for child in children):
            return node
        for value in node.values():
            if found := _find_parent(value, element_id):
                return found
    elif isinstance(node, list):
        for value in node:
            if found := _find_parent(value, element_id):
                return found
    return None
