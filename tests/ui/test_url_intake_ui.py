"""URL checklist presentation and Tk hand-off tests (no network or clipboard writes)."""
import threading
import time
import tkinter as tk
from tkinter import ttk
import unittest

from src.ui.url_intake_view import UrlIntakePane, copyable_url, present_items
from src.ui.workbench import recommend


class UrlIntakeViewTests(unittest.TestCase):
    def test_priorities_group_and_unverified_link_is_not_copyable(self):
        rows = present_items({"items": [
            {"title": "外壳", "priority": "optional", "url": "https://example.org/enclosure"},
            {"title": "图纸", "priority": "required", "url": "javascript:alert(1)"},
            {"title": "其他", "priority": "unknown"},
            {"title": "驱动", "priority": "conditional"},
        ]})
        self.assertEqual([r.title for r in rows], ["图纸", "外壳", "驱动", "其他"])
        self.assertIsNone(rows[0].url)
        self.assertEqual(rows[1].url, "https://example.org/enclosure")
        self.assertEqual(rows[1].group, rows[2].group)
        for link in ("file:///docs", "https://@example.org/a", "https://a:b@example.org/a",
                     "https://example.org:90/a", "https://example.org/a\n"):
            self.assertIsNone(copyable_url(link))
        self.assertEqual(recommend(context="url").route, "url")

    def test_tk_paste_and_late_result_do_not_override_current_url(self):
        try:
            win = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        win.withdraw()
        started, allow_finish = threading.Event(), threading.Event()
        calls = []

        def analyzer(url, *, pasted_text=None):
            calls.append((url, pasted_text))
            if url.endswith("/stale"):
                started.set()
                allow_finish.wait(3)
                status, title = "live", "不会显示的旧结果"
            else:
                status, title = "pasted", "当前粘贴正文"
            return {"title": title, "source_status": status,
                    "items": [{"title": "发布说明", "priority": "required", "url": None}],
                    "next_action": "手动下载后清点文件。"}

        pane = None
        try:
            pane = UrlIntakePane(ttk.Frame(win), lambda: None, analyzer=analyzer)
            pane.url.set("https://example.org/stale")
            self.assertFalse(calls)
            pane.start()
            self.assertTrue(started.wait(2))
            pane.url.set("https://example.org/current")
            self.assertFalse(pane.table.get_children())
            pane.start(pasted_text="明确通过用户操作传入的公开正文")
            until = time.monotonic() + 4
            while pane.pending and time.monotonic() < until:
                win.update()
                time.sleep(.02)
            self.assertIn("当前粘贴正文", pane.head.get())
            self.assertIn("你粘贴的页面正文", pane.head.get())
            self.assertTrue(pane.copy_button.instate(["disabled"]))
            allow_finish.set()
            win.update()
            self.assertNotIn("旧结果", pane.head.get())
            self.assertEqual(calls, [("https://example.org/stale", None),
                                     ("https://example.org/current", "明确通过用户操作传入的公开正文")])
        finally:
            allow_finish.set()
            if pane is not None:
                pane.close()
            win.update()
            win.destroy()
