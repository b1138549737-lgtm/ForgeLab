"""Exercise the three AI entry points with real Tk and no remote requests."""
import json
from pathlib import Path
import subprocess
import sys
import tkinter as tk
import unittest
from unittest.mock import patch

from src.ui.help_view import HelpPane, mcp_snippet
from src.web_intake.ai_review import build_review


class HelpOnboardingTests(unittest.TestCase):
    def test_frozen_config_points_to_sibling_mcp_not_gui(self):
        executable = str(Path.cwd() / "Moved ForgeLab" / "ForgeLab.exe")
        expected = str(Path(executable).with_name("ForgeLab-MCP.exe"))
        with patch.object(sys, "frozen", True, create=True), patch.object(sys, "executable", executable):
            config = json.loads(mcp_snippet("opencode"))
            self.assertEqual(config["mcp"]["servers"]["forgelab"]["command"], [expected])
            self.assertNotIn("enabled", config["mcp"]["servers"]["forgelab"])
            toml_line = next(s for s in mcp_snippet("codex").splitlines() if s.startswith("command"))
            self.assertEqual(json.loads(toml_line.partition("=")[2].strip()), expected)

    def test_real_tk_onboarding(self):
        path = Path(__file__).resolve()
        obj = subprocess.run([sys.executable, "-B", "-c", f"import runpy; runpy.run_path({str(path)!r},run_name='__main__')"],
                             cwd=path.parents[2], capture_output=True, text=True, timeout=15)
        self.assertEqual(obj.returncode, 0, obj.stdout+obj.stderr)
        self.assertNotIn("Tcl_AsyncDelete", obj.stderr)

    def exercise_ui(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        root.withdraw()
        pane = HelpPane(root)
        pane.pack(fill="both",expand=True)
        root.update_idletasks()
        try:
            self.assertEqual(pane.tabs.select(), str(pane.offline))
            self.assertEqual(pane.tabs.tab(pane.offline, "text"), "网页 AI（无需密钥）")
            self.assertEqual(pane.tabs.tab(pane.cloud, "text"), "软件内 AI（自填密钥）")
            self.assertEqual(pane.tabs.tab(pane.mcp, "text"), "Codex / OpenCode（MCP）")
            self.assertIn("先生成", pane.draft_state.get())
            with (patch("src.ui.help_view.complete") as remote, patch.object(pane,"clipboard_clear"),
                  patch.object(pane,"clipboard_append") as copy):
                pane.generate()
                self.assertIn("已有", pane.draft_state.get())
                pane.copy_button.invoke()
                copy.assert_called_once()
                self.assertIn("没有联网", pane.note.get())
                remote.assert_not_called()

                pane.invalidate_context()
                review = build_review({"source_status":"live", "title":"测试项目",
                                       "items":[{"title":"物料清单候选","source":"作者页","note":"BOM 见原页。"}]})
                self.assertTrue(pane.adopt_evidence_review(review))
                self.assertEqual(pane.tabs.select(), str(pane.cloud))
                self.assertIn("已有", pane.draft_state.get())
                self.assertTrue(pane.key_entry.cget("show"))
                self.assertEqual(str(pane.address.cget("state")), "readonly")
                pane.preview_button.invoke()
                self.assertIn("密钥", pane.note.get())
                remote.assert_not_called()

                pane.key.set("test-key-not-for-network")
                pane.model.set("mock-model")
                pane.preview_button.invoke()
                pop = next(x for x in pane.winfo_children() if isinstance(x,tk.Toplevel))
                texts = [x.get("1.0","end-1c") for x in pop.winfo_children() if isinstance(x,tk.Text)]
                self.assertTrue(any("测试项目" in s and "系统说明" in s for s in texts))
                self.assertFalse(any("test-key-not-for-network" in s for s in texts))
                self.assertIn("可能计费", pop.title())
                pop.destroy()
                remote.assert_not_called()

                pane.vendor.set("自定义")
                pane._preset()
                self.assertEqual(pane.key.get(),"")
                self.assertEqual(str(pane.address.cget("state")), "normal")
                pane.tabs.select(pane.mcp)
                with patch.object(Path,'is_file',return_value=False):
                    pane._copy_mcp("opencode")
                    self.assertIn("未复制",pane.note.get())
                with patch.object(Path,'is_file',return_value=True):
                    pane._copy_mcp("opencode")
                self.assertIn("forgelab", copy.call_args.args[0])
                self.assertIn("未改动", pane.note.get())
                remote.assert_not_called()
        finally:
            root.destroy()


if __name__ == "__main__":
    r = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite([HelpOnboardingTests("exercise_ui")]))
    raise SystemExit(0 if r.wasSuccessful() else 1)
