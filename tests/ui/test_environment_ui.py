"""F06 interface checks: intent gate, explicit probe, and trusted link presentation."""
from pathlib import Path
import time
import tkinter as tk
from tkinter import ttk
import unittest

from src.ui.environment_view import EnvironmentPane, PACKAGE, REBUILD, label_status, official_source


class EnvironmentViewTests(unittest.TestCase):
    def test_official_sources_do_not_follow_redirect_lookalikes(self):
        known = "https://www.keil.arm.com/uv/"
        self.assertEqual(official_source(known), known)
        for untrusted in ("https://www.keil.arm.com.example.org/",
                          "https://evil.example@www.keil.arm.com/", "http://docs.espressif.com/",
                          "file:///E:/a", "https://docs.espressif.com:123/"):
            self.assertIsNone(official_source(untrusted))
        self.assertEqual(label_status("NOT_FOUND"), "未发现")
        self.assertNotEqual(label_status("FOUND_UNVERIFIED"), label_status("READY"))

    def test_tk_current_package_never_probes_and_manual_path_requires_check(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        root.withdraw()
        calls = []
        materials = Path("已导入资料")

        def check(intent, profile, manual, untrusted_roots):
            calls.append((intent, profile, manual, untrusted_roots))
            return {"tools": [{"id": "keil", "label": "Keil", "status": "FOUND_UNVERIFIED",
                               "source": "manual", "path": manual["keil"],
                               "official_url": "https://www.keil.arm.com/uv/"}],
                    "next_action": "核对作者给出的版本要求"}

        pane = None
        try:
            pane = EnvironmentPane(ttk.Frame(root), checker=check,
                                   get_untrusted_roots=lambda: (materials,))
            self.assertEqual(pane.intent.get(), PACKAGE)
            pane.check()
            self.assertFalse(calls)
            self.assertIsNone(pane.job)
            pane.intent.set(REBUILD)
            pane.profile.set("Keil（STM32）")
            pane.invalidate()
            self.assertEqual(tuple(pane.table.get_children()), ("keil",))
            pane.set_manual("keil", r"E:\开发工具\UV4.exe")
            self.assertFalse(calls)
            pane.check()
            deadline = time.monotonic() + 5
            while pane.pending and time.monotonic() < deadline:
                root.update()
                time.sleep(.02)
            self.assertEqual(calls, [("rebuild", "keil", {"keil": r"E:\开发工具\UV4.exe"}, (materials,))])
            self.assertEqual(pane.table.item("keil", "values")[1], "发现但未验证")
            self.assertEqual(pane.next_action.get(), "核对作者给出的版本要求")
            pane.intent.set(PACKAGE)
            pane.invalidate()
            self.assertFalse(pane.table.get_children())
            pane.check()
            self.assertEqual(len(calls), 1)
        finally:
            if pane is not None:
                pane.close()
            root.update()
            root.destroy()
