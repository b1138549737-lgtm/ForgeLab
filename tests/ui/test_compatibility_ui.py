"""Presentation does not replace or strengthen the F04 evidence verdict."""
from pathlib import Path
import unittest

from src.ui.compatibility_view import builtins, signal_rows, state_name


class CompatibilityViewTests(unittest.TestCase):
    def test_results_reflect_checker_not_numbers(self):
        result = {"signal_checks": [
            {"signal": "SDA", "status": "UNKNOWN", "diagram_gpio": 10,
             "firmware_gpio": None, "reason": "缺同次构建证据"},
            {"signal": "SCL", "status": "MATCH", "diagram_gpio": 9,
             "firmware_gpio": 9},
        ]}
        rows = signal_rows(result)
        self.assertEqual(rows[0], ("SDA", "GPIO 10", "—", "未知", "缺同次构建证据"))
        self.assertEqual(rows[1][:4], ("SCL", "GPIO 9", "GPIO 9", "一致"))

    def test_file_and_build_labels_are_independent(self):
        self.assertEqual(state_name({"status": "MATCH"}), "一致")
        self.assertEqual(state_name("PORTABLE_CONSISTENT"), "便携摘要内部一致")
        self.assertEqual(state_name("NOT_EVALUATED"), "未评估")

    def test_demo_paths_pin_evidence_and_release_ids(self):
        drawings, releases = builtins(Path("repo"))
        self.assertTrue(drawings["B"].name.startswith("ForgeLab-B-"))
        self.assertTrue(releases["A"].name.startswith("A-"))
        self.assertIn("evidence", drawings["B"].parts)
        self.assertIn("releases", releases["A"].parts)
