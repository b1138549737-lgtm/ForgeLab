"""View-only presentation, independent of the scanner implementation."""
import unittest

from src.ui.checklist_view import view_rows


class ChecklistViewTests(unittest.TestCase):
    def test_one_item_retains_note_and_relative_evidence(self):
        self.assertEqual(
            view_rows([{"title": "固件", "status": "candidate", "evidence": ["目录/主程序.hex"],
                        "note": "不能确认对应版次。"}]),
            [("固件", "待确认", ["目录/主程序.hex"], "不能确认对应版次。")],
        )

    def test_reject_private_or_external_paths(self):
        output = view_rows([{"title": "目录", "status": "unknown",
                             "evidence": ["D:/private.txt", "../above.txt", "/root.txt",
                                          "folder\\说明.txt", "\\\\server\\share\\file", "a\nb"]}])
        self.assertEqual(output, [("目录", "未知", ["folder\\说明.txt"], "")])
