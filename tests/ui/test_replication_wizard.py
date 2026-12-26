"""UI routes for the five-stage source guide, without device/web/provider calls."""
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import patch

from src.ui.replication_wizard import affordance, material_prompt
from src.ui.url_intake_view import UrlIntakePane, copyable_url


class FiveStepTests(unittest.TestCase):
    def test_unknown_action_never_becomes_url_or_command(self):
        action = affordance({"action": "https://example.com/start"}, copyable_url)
        self.assertEqual(action[0], "sources")
        blocked = {"action": "open_source", "status": "needs_evidence", "items": []}
        self.assertEqual(affordance(blocked, copyable_url, "https://example.com")[0], "sources")
        self.assertEqual(affordance({"action": "local_intake", "items": []}, copyable_url)[0], "sources")
        flash = {"action": "copy_flash_checklist", "status": "needs_evidence"}
        self.assertEqual(affordance(flash, copyable_url)[0], "flash_preflight")

    def test_purchase_prompt_asks_for_evidence_not_order(self):
        prompt = material_prompt({"items": [{"title": "作者 BOM", "note": "板版未定"}]})
        self.assertIn("作者 BOM", prompt)
        self.assertIn("不要登录、加购物车、下单", prompt)
        self.assertIn("板版未定", prompt)

    def test_open_original_button_is_explicit_and_url_is_canonical(self):
        try:
            win = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        win.withdraw()
        pane = None
        try:
            pane = UrlIntakePane(ttk.Frame(win), lambda: None)
            with patch("src.ui.url_intake_view.webbrowser.open_new_tab", return_value=True) as go:
                pane.url.set("https://github.com/author/board?token=example#preview")
                go.assert_not_called()
                self.assertEqual(pane.get_source_page(), "https://github.com/author/board")
                pane.open_project.invoke()
                go.assert_called_once_with("https://github.com/author/board")
                pane.url.set("https://127.0.0.1/secret")
                pane.open_project.invoke()
                self.assertEqual(go.call_count, 1)
            self.assertEqual(len(pane.wizard.nav.get_children()), 5)
        finally:
            if pane is not None:
                pane.close()
            win.update()
            win.destroy()
