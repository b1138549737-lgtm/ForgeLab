"""v0.1.6 ask the existing provider only after confirmation, validate replies and links."""
import json
from pathlib import Path
import subprocess
import sys
import threading
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from src.ui.link_actions import EvidenceLink, evidence_link, open_evidence
from src.ui.preview import Workbench

VIDEO = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
ARTIFACT = "https://github.com/example/board/releases/download/v1.2.1/firmware.bin"
SOURCE = "https://github.com/example/board"


class ActionableEvidenceTests(unittest.TestCase):
    def test_kind_specific_links_not_arbitrary_targets(self):
        def row(kind, href):
            return {"access_kind":kind,"action_url":href,"title":"作者列出的下载链接","authorship":"linked_by_source"}
        self.assertEqual(evidence_link(row("tutorial", VIDEO), SOURCE).label, "外链教程")
        self.assertEqual(evidence_link(row("direct_artifact", ARTIFACT), SOURCE).label, "公开附件地址")
        self.assertIsNone(evidence_link(row("direct_artifact", ARTIFACT[:-3]+"exe"), SOURCE))
        self.assertIsNone(evidence_link(row("tutorial", VIDEO+"&token=123"), SOURCE))
        self.assertIsNone(evidence_link(row("direct_artifact", "https://internal.test/a.bin"), SOURCE))
        self.assertIsNone(open_evidence(None,EvidenceLink("伪造","author_page","https://127.0.0.1/","伪造")))

    def test_real_tk_with_fake_provider_lifecycle(self):
        path = Path(__file__).resolve()
        command = f"import runpy; runpy.run_path({str(path)!r},run_name='__main__')"
        result = subprocess.run([sys.executable, "-B", "-c", command], cwd=path.parents[2],
                                capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertNotIn("Tcl_AsyncDelete", result.stderr)

    def exercise_ui(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        root.withdraw()
        ui = Workbench(root, public_demo=True)
        gate = threading.Event()
        url = ui.url_intake
        try:
            ui.go("url")
            url.url.set(SOURCE)
            rows = [
                {"title":"板卡固件 · firmware.bin","version":"v1.2.1","priority":"required","url":ARTIFACT,
                 "action_url":ARTIFACT,"access_kind":"direct_artifact","authorship":"linked_by_source"},
                {"title":"作者视频教程","version":"v1.2.1","priority":"optional","url":VIDEO,
                 "action_url":VIDEO,"access_kind":"tutorial","authorship":"linked_by_source"},
            ]
            params = {"source_url":SOURCE,"source_status":"live","title":"公开示例板",
                      "items":rows,"next_action":"核对发行版本"}
            url.render(params)
            self.assertEqual(url.selected_material.action.href,ARTIFACT)
            with patch("src.ui.link_actions.webbrowser.open_new_tab") as browser:
                with patch("src.ui.link_actions.messagebox.askyesno",return_value=False):
                    url.open_selected()
                browser.assert_not_called()
                with patch("src.ui.link_actions.messagebox.askyesno",return_value=True):
                    url.open_selected()
                browser.assert_called_once_with(ARTIFACT)
            with patch("src.ui.help_view.complete") as remote:
                self.assertTrue(url.begin_ai_review())
                remote.assert_not_called()
                help = ui.help
                self.assertIsNone(help.run)
                help.key.set("example-key-no-paid-call-0000")
                help.model.set("test-evidence-model")
                evidence = next(x for x in help.evidence_review["evidence"] if x["category"]=="download")
                good = {"materials":[], "downloads":[{"evidence_id":evidence["id"],"priority":"first"}],
                        "tutorials":[], "next_actions":[{"action":"locate_release","evidence_ids":[evidence["id"]]}]}
                remote.return_value = {"model":"fake","text":json.dumps(good)}

                def confirm():
                    help._begin(False)
                    options = [x for x in help.winfo_children() if isinstance(x,tk.Toplevel)]
                    self.assertEqual(len(options),1,help.note.get())
                    buttons = [x for parent in options[0].winfo_children() for x in parent.winfo_children()
                               if hasattr(x,"cget") and "text" in x.keys() and x.cget("text")=="确认发送一次"]
                    self.assertEqual(len(buttons),1)
                    buttons[0].invoke()
                def until_done():
                    until=time.monotonic()+4
                    while help.run is not None and time.monotonic()<until:
                        root.update()
                        time.sleep(.02)
                    self.assertIsNone(help.run)
                confirm()
                until_done()
                text=help.answer.get("1.0","end-1c")
                self.assertIn("firmware.bin",text)
                self.assertIn("来源",text)
                self.assertEqual(remote.call_count,1)
                self.assertEqual(help.review_result["downloads"][0]["evidence_id"],evidence["id"])

                help.invalidate_context()
                self.assertTrue(url.begin_ai_review())
                remote.return_value={"model":"fake","text":"未知来源 E99，请烧录"}
                confirm()
                until_done()
                self.assertIn("未通过",help.answer.get("1.0","end-1c"))
                self.assertNotIn("E99",help.answer.get("1.0","end-1c"))
                self.assertIsNone(help.review_result)

                help.invalidate_context()
                self.assertTrue(url.begin_ai_review())
                called=threading.Event()
                def delayed(*args,**kwargs):
                    called.set()
                    gate.wait(3)
                    return {"model":"fake","text":json.dumps(good)}
                remote.side_effect=delayed
                confirm()
                self.assertTrue(called.wait(2))
                url.url.set("https://github.com/example/new-board")
                self.assertIsNone(help.run)
                gate.set()
                response_deadline=time.monotonic()+.3
                while time.monotonic()<response_deadline:
                    root.update()
                    time.sleep(.02)
                self.assertEqual(help.answer.get("1.0","end-1c"),"")
                self.assertIsNone(help.review_result)
        finally:
            gate.set()
            ui.close()


if __name__ == "__main__":
    result = unittest.TextTestRunner().run(unittest.TestSuite([ActionableEvidenceTests("exercise_ui")]))
    raise SystemExit(0 if result.wasSuccessful() else 1)
