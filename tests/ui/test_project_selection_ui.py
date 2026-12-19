"""F05 project selection and clipboard presentation. No external files or network."""
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk
import unittest

from src.ui.checklist_view import ChecklistPane, missing_question, selection_state


class ProjectSelectionTests(unittest.TestCase):
    def test_pending_selection_does_not_inherit_previous_choice(self):
        data = {"projects": ["甲/工程.eprj3", "乙/工程.eprj3", "D:/outside.eprj3"],
                "selected_project": "甲/工程.eprj3", "requires_selection": True}
        self.assertEqual(selection_state(data), (("甲/工程.eprj3", "乙/工程.eprj3"), None, True))
        data["requires_selection"] = False
        self.assertEqual(selection_state(data)[1], "甲/工程.eprj3")
        data["selected_project"] = "no-longer-available.eprj3"
        self.assertIsNone(selection_state(data)[1])

    def test_question_contains_only_fixed_missing_labels(self):
        data = {"items": [
            {"title": "原理图 / PCB 原工程", "status": "missing", "evidence": [], "note": "D:/private"},
            {"title": "说明材料", "status": "attention", "evidence": []},
            {"title": "发布与构建记录", "status": "missing", "evidence": ["D:/outside"]},
            {"title": "D:/private", "status": "missing", "evidence": []},
        ]}
        question = missing_question(data)
        self.assertIn("原理图或 PCB 原工程", question)
        self.assertNotIn("D:/", question)
        self.assertNotIn("构建记录", question)
        self.assertNotIn("使用或发布说明", question)
        self.assertIsNone(missing_question(dict(data, requires_selection=True)))
        self.assertIsNone(missing_question({"items": []}))

    def test_tk_user_selects_then_folder_resets(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        root.withdraw()
        calls = []

        def scanner(path, selected_project=None):
            folder = Path(path).name
            calls.append((folder, selected_project))
            names = ["甲/原理图.eprj3", "乙/原理图.eprj3"]
            if folder == "other":
                return {"root_name": folder, "projects": [], "items": []}
            return {"root_name": folder, "projects": names, "selected_project": selected_project,
                    "requires_selection": selected_project is None, "items": [
                        {"title": "说明材料", "status": "missing", "evidence": []}
                    ]}

        pane = None
        try:
            pane = ChecklistPane(ttk.Frame(root), scanner=scanner)

            def wait_for_ui():
                until = time.monotonic() + 5
                while pane.summary.get().startswith("正在扫描") and time.monotonic() < until:
                    root.update()
                    time.sleep(.02)
                self.assertFalse(pane.summary.get().startswith("正在扫描"))

            pane.open(Path("two_projects"))
            wait_for_ui()
            self.assertEqual(pane.project.get(), "")
            self.assertFalse(pane.rows)
            self.assertIsNone(pane.question)
            pane.project.set("乙/原理图.eprj3")
            pane.select_project()
            wait_for_ui()
            self.assertEqual(pane.project.get(), "乙/原理图.eprj3")
            self.assertEqual(calls[-1], ("two_projects", "乙/原理图.eprj3"))
            self.assertEqual(len(pane.rows), 1)
            self.assertTrue(pane.question)
            pane.open(Path("other"))
            wait_for_ui()
            self.assertEqual(calls[-1], ("other", None))
            self.assertEqual(pane.project.get(), "")
            self.assertFalse(pane.rows)
            self.assertIsNone(pane.question)
        finally:
            if pane is not None:
                pane.close()
            # Let pending Treeview virtual events flush before destroying the test root.
            root.update()
            root.destroy()
