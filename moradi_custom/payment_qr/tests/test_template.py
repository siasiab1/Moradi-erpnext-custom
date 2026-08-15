from __future__ import annotations

import json
import unittest
from pathlib import Path

from moradi_custom.payment_qr.template import (
    CAPTION_ELEMENT_ID,
    QR_ELEMENT_ID,
    QR_SIZE_PX,
    patch_template_data,
)


class TestTemplatePatch(unittest.TestCase):
    def test_template_patch_is_minimal_and_idempotent(self):
        fixture = Path(__file__).with_name("template_sample.json")
        data = json.loads(fixture.read_text(encoding="utf-8"))
        editor = data["editor"]
        compiled = data["compiled"]
        self.assertTrue(patch_template_data(editor, compiled))
        self.assertFalse(patch_template_data(editor, compiled))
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
