"""F07 guide recommendations must stay scoped to the selected workflow."""
import tkinter as tk
from tkinter import ttk
import unittest

from src.ui.workbench import GuidePane, recommend


class WorkbenchGuideTests(unittest.TestCase):
    def test_latest_import_state_controls_only_primary_recommendation(self):
        self.assertEqual(recommend().route, "choose")
        waiting = recommend(has_folder=True, scan_state="selection")
        self.assertEqual(waiting.route, "materials")
        self.assertIn("多个工程", waiting.title)
        self.assertIn("不会", waiting.detail)
        self.assertEqual(recommend(has_folder=True, scan_state="failed").route, "choose")

    def test_t2_preserves_manual_decision_and_scoped_recovery(self):
        conflict = recommend(context="demo", report={"overall": "SIGNAL_CONFLICT"})
        self.assertIn("手动", conflict.button)
        self.assertEqual(conflict.route, "comparison")
        fixed = recommend(context="demo", report={"overall": "SCOPED_MATCH"})
        self.assertIn("不是整板", fixed.title)
        materials = recommend(context="materials", has_folder=True,
                              report={"overall": "SIGNAL_CONFLICT"})
        self.assertEqual(materials.route, "materials")

    def test_tk_one_primary_and_mode_is_visible_at_minimum_width(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        root.geometry("850x650")
        root.withdraw()
        routes = []
        try:
            pane = GuidePane(ttk.Frame(root), routes.append, simulated_demo=True)
            pane.render(recommend(), source="未选择", proof="模拟样例", environment="未检查")
            self.assertEqual(str(pane.primary["style"]), "Accent.TButton")
            self.assertEqual(pane.labels["proof"].get(), "模拟样例")
            pane.primary.invoke()
            self.assertEqual(routes, ["choose"])
        finally:
            root.update()
            root.destroy()
