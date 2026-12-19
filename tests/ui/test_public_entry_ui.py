"""v0.1.3 generic URL dispatch and positive public excerpt (no outbound requests)."""
import sys
from types import ModuleType
import unittest
from unittest.mock import Mock, patch

from src.ui.url_intake_view import excerpt_for_draft, run_intake


class PublicEntryTests(unittest.TestCase):
    def test_plain_non_oshwhub_url_routes_to_the_generic_reader(self):
        reader = ModuleType("src.web_intake.public_page")
        reader.analyze_public_url = Mock(return_value={"source_status": "live", "items": []})
        with patch.dict(sys.modules, {"src.web_intake.public_page": reader}):
            url = "https://projects.example.org/hardware/release"
            self.assertEqual(run_intake(url)["source_status"], "live")
            reader.analyze_public_url.assert_called_once_with(url)
            with patch("src.ui.url_intake_view.run_sources",
                       return_value={"source_status": "pasted"}) as fallback:
                no_url = run_intake("", pasted_text="作者公开说明：先核对图纸")
            self.assertEqual(no_url["source_status"], "pasted")
            fallback.assert_called_once_with({"project_text": "作者公开说明：先核对图纸"})
            self.assertEqual(reader.analyze_public_url.call_count, 1)

    def test_excerpt_redacts_codes_and_preserves_status_boundary(self):
        body = "V1.2.1 需要原理图和板卡清单；网盘提取码：x123"
        self.assertFalse(excerpt_for_draft({"source_status": "unavailable", "public_excerpt": body}))
        self.assertFalse(excerpt_for_draft({"source_status": "pasted", "public_excerpt": body}))
        note = excerpt_for_draft({"source_status": "snapshot", "public_excerpt": body})
        self.assertIn("本地版本快照", note)
        self.assertIn("原理图", note)
        self.assertNotIn("x123", note)
