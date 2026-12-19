"""v0.1.2 real Tk transfer: local, editable, no URLs or keys required."""
import gc
from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from src.ui.preview import Workbench


class MultiSourceViewTests(unittest.TestCase):
    def test_editor_review_and_handoff_preserve_consent_and_stale_guard(self):
        # Full application lifecycle gets its own Tk interpreter/process, as in desktop use.
        path = Path(__file__).resolve()
        cmd = f"import runpy; runpy.run_path({str(path)!r},run_name='__main__')"
        result = subprocess.run([sys.executable, "-B", "-c", cmd],
                                cwd=path.parents[2], capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("invalid command", result.stderr)
        self.assertNotIn("Tcl_AsyncDelete", result.stderr)

    def exercise_real_app(self):
        try:
            win = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        win.withdraw()
        ui = None
        try:
            ui = Workbench(win, public_demo=True)
            ui.go("url")
            win.update()
            url = ui.url_intake
            url.url.set("")
            self.assertFalse(url.paste.instate(["disabled"]))
            self.assertTrue(url.read.instate(["disabled"]))
            popup = url.paste_dialog()
            popup.withdraw()
            popup.fields["project_text"].insert("1.0", "作者说明：V2.0 请下载对应原理图。")
            popup.fields["video_text"].insert("1.0", "B站教程是装配演示，不是固件。")
            popup.fields["disk_text"].insert("1.0", "网盘可见文件：v2.0.step；其余文件登录后显示。")
            with patch("src.web_intake.fetch", side_effect=AssertionError("Unexpected fetch")), \
                 patch("src.ui.help_view.complete", side_effect=AssertionError("Unexpected send")):
                popup.generate()
                self.assertIsNotNone(popup.draft_stamp)
                self.assertIn("网盘",popup.draft.get("1.0", "end-1c"))
                popup.draft.insert("end", "\n口令：SAFE-1234")
                popup.handoff()
                self.assertTrue(popup.winfo_exists())
                self.assertNotIn("SAFE-1234",popup.draft.get("1.0", "end-1c"))
                self.assertIn("再次核对",popup.status.get())

                ui.help._set_draft("请保留当前草稿")
                popup.handoff()
                self.assertIn("未覆盖",popup.status.get())
                self.assertEqual(ui.help.draft.get("1.0", "end-1c"), "请保留当前草稿")

                ui.help._set_draft("")
                popup.handoff()
                self.assertFalse(popup.winfo_exists())
                self.assertEqual(ui.tabs.select(), str(ui.help))
                self.assertTrue(ui.help.source_draft)
                self.assertIsNone(ui.help.run)
                ui.help.draft.insert("end", "\n访问密码abcd")
                with self.assertRaisesRegex(ValueError,"尚未复制或发送"):
                    ui.help._review()
                self.assertNotIn("abcd", ui.help.draft.get("1.0", "end-1c"))
                self.assertTrue(ui.help._review())
                url.url.set("https://example.org/new-project")
                self.assertEqual(ui.help.draft.get("1.0", "end-1c"), "")
                self.assertIsNone(ui.help.stamp)
        finally:
            if ui:
                stop = time.monotonic() + 3
                while ui.compatibility.pending and time.monotonic() < stop:
                    win.update()
                    time.sleep(.02)
                ui.close()
            else:
                win.destroy()
            ui = url = popup = win = None
            gc.collect()


if __name__ == "__main__":
    outcome = unittest.TextTestRunner().run(unittest.TestSuite([MultiSourceViewTests("exercise_real_app")]))
    raise SystemExit(0 if outcome.wasSuccessful() else 1)