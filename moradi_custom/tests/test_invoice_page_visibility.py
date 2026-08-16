from __future__ import annotations

import copy
import unittest

from moradi_custom.invoice_page_visibility import (
    CSS_SENTINEL,
    HEADER_ELEMENT_ID,
    HEADER_HEIGHT_PROBE_ID,
    HEADER_PAGINATION_CSS_SENTINEL,
    HEADER_REGION_HEIGHT,
    PAGE_COUNT_CLASS,
    PAGE_COUNT_PROBE_ID,
    PAGE_VARIANTS,
    patch_page_visibility,
)


class TestInvoicePageVisibility(unittest.TestCase):
    def setUp(self):
        editor_header_artwork = [{"id": HEADER_ELEMENT_ID, "type": "image"}]
        compiled_header_artwork = [
            {
                "id": "HeaderRow",
                "type": "rectangle",
                "childrens": [{"id": HEADER_ELEMENT_ID, "type": "image"}],
            }
        ]
        footer_artwork = [
            {
                "id": "FooterRow",
                "type": "rectangle",
                "childrens": [{"id": "MFFooterTopGold", "type": "rectangle"}],
            }
        ]
        self.editor_header = [_all_pages(editor_header_artwork)]
        self.editor_body = [
            {"type": "page", "childrens": [{"id": "UnchangedEditorBody"}]}
        ]
        self.editor_footer = [_all_pages(footer_artwork[0]["childrens"])]
        self.compiled = {
            "header": {
                name: copy.deepcopy(compiled_header_artwork) for name in PAGE_VARIANTS
            },
            "body": [{"type": "page", "childrens": [{"id": "UnchangedBody"}]}],
            "footer": {name: copy.deepcopy(footer_artwork) for name in PAGE_VARIANTS},
        }
        self.settings = {
            "page": {
                "headerHeight": 170.08,
                "headerHeightWithMargin": 170.08,
                "marginTop": 0,
            }
        }

    def test_first_header_last_footer_with_single_page_fallback(self):
        editor_body_before = copy.deepcopy(self.editor_body[0]["childrens"])
        compiled_body_before = copy.deepcopy(self.compiled["body"][0]["childrens"])
        changed, css = patch_page_visibility(
            self.editor_header,
            self.editor_body,
            self.editor_footer,
            self.compiled,
            self.settings,
            "existing-css",
        )

        self.assertTrue(changed)
        self.assertTrue(
            all(
                [child["id"] for child in self.compiled["header"][variant]]
                == [HEADER_HEIGHT_PROBE_ID]
                for variant in PAGE_VARIANTS
            )
        )
        self.assertTrue(
            all(
                [child["id"] for child in page["childrens"]]
                == [HEADER_HEIGHT_PROBE_ID]
                for page in self.editor_header
            )
        )
        self.assertEqual(self.editor_body[0]["childrens"][1:], editor_body_before)
        self.assertEqual(self.compiled["body"][0]["childrens"][1:], compiled_body_before)
        self.assertEqual(_count(self.editor_body, HEADER_ELEMENT_ID), 1)
        self.assertEqual(_count(self.compiled["body"], HEADER_ELEMENT_ID), 1)
        self.assertEqual(
            self.settings["page"]["headerHeight"], HEADER_REGION_HEIGHT
        )
        self.assertEqual(
            self.settings["page"]["headerHeightWithMargin"], HEADER_REGION_HEIGHT
        )
        self.assertTrue(self.compiled["footer"]["firstPage"])
        self.assertEqual(self.compiled["footer"]["oddPage"], [])
        self.assertEqual(self.compiled["footer"]["evenPage"], [])
        self.assertTrue(self.compiled["footer"]["lastPage"])
        probe = _find(self.compiled["footer"]["firstPage"], PAGE_COUNT_PROBE_ID)
        self.assertEqual(probe["classes"], [PAGE_COUNT_CLASS])
        self.assertEqual(probe["style"], {"display": "none"})
        self.assertIn(CSS_SENTINEL, css)
        self.assertIn(":has(~ #footer-render-container)", css)
        self.assertIn("break-inside: avoid", css)
        self.assertIn("overflow: hidden", css)
        self.assertIn(HEADER_PAGINATION_CSS_SENTINEL, css)
        self.assertIn("#header-render-container ~ #header-render-container", css)

    def test_patch_is_idempotent(self):
        _, css = patch_page_visibility(
            self.editor_header,
            self.editor_body,
            self.editor_footer,
            self.compiled,
            self.settings,
            "",
        )
        snapshot = copy.deepcopy(
            (
                self.editor_header,
                self.editor_body,
                self.editor_footer,
                self.compiled,
                self.settings,
                css,
            )
        )
        changed, css = patch_page_visibility(
            self.editor_header,
            self.editor_body,
            self.editor_footer,
            self.compiled,
            self.settings,
            css,
        )

        self.assertFalse(changed)
        self.assertEqual(
            (
                self.editor_header,
                self.editor_body,
                self.editor_footer,
                self.compiled,
                self.settings,
                css,
            ),
            snapshot,
        )
        self.assertEqual(_count(self.editor_body, HEADER_ELEMENT_ID), 1)
        self.assertEqual(_count(self.compiled["body"], HEADER_ELEMENT_ID), 1)
        self.assertEqual(css.count(CSS_SENTINEL), 1)
        self.assertEqual(css.count(HEADER_PAGINATION_CSS_SENTINEL), 1)


def _all_pages(children):
    return {
        "type": "page",
        "childrens": copy.deepcopy(children),
        "firstPage": True,
        "oddPage": True,
        "evenPage": True,
        "lastPage": True,
    }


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


def _count(node, element_id):
    if isinstance(node, dict):
        return int(node.get("id") == element_id) + sum(
            _count(value, element_id) for value in node.values()
        )
    if isinstance(node, list):
        return sum(_count(value, element_id) for value in node)
    return 0


if __name__ == "__main__":
    unittest.main()
