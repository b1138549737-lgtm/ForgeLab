"""100%-scaled real Tk URL foreground, using author-linked light cube evidence offline."""
from pathlib import Path
import subprocess
import sys
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from src.ui.url_intake_view import UrlIntakePane, present_items, quick_evidence, result_primary

CUBE = "https://oshwhub.com/jiangchao/ws2812-guang-mo-fang-kai-yuan"
REPO = "https://github.com/gcrisis/ws2812-cube"
VIDEO = "https://www.bilibili.com/video/BV1ev411k7mh/"
DATA = {
    "title": "WS2812 光魔方开源",
    "source_url": CUBE,
    "source_status": "live",  # replay of observed public links, not a live network test
    "source_detail": "来源链接来自作者项目页；没有可核对的完整物料表。",
    "items": [
        {"title":"作者 GitHub 工程资料", "access_kind":"author_page", "action_url":REPO,
         "authorship":"linked_by_source","priority":"conditional","url":REPO},
        {"title":"作者 B 站教程", "access_kind":"tutorial", "action_url":VIDEO,
         "authorship":"linked_by_source","priority":"optional","url":VIDEO},
    ],
}


class ForegroundTests(unittest.TestCase):
    def test_choose_only_typed_actions_and_put_actual_tutorial_before_landing(self):
        candidates = quick_evidence(present_items(DATA))
        kind, pick = result_primary(candidates)
        self.assertEqual(kind,"open")
        self.assertEqual(pick.action.href, VIDEO)
        self.assertEqual(len(candidates),2)
        self.assertEqual(result_primary(()),("paste",None))

    def test_compact_user_entry(self):
        path = Path(__file__).resolve()
        cmd = f"import runpy; runpy.run_path({str(path)!r},run_name='__main__')"
        outcome = subprocess.run([sys.executable, "-B", "-c",cmd],cwd=path.parents[2],
                                 capture_output=True,text=True,timeout=18)
        self.assertEqual(outcome.returncode,0,outcome.stdout+outcome.stderr)
        self.assertNotIn("Tcl_AsyncDelete",outcome.stderr)

    def exercise_tk(self):
        try:
            root=tk.Tk()
        except tk.TclError as exc:
            self.skipTest(str(exc))
        root.tk.call("tk","scaling",96/72)
        root.geometry("850x530+10+10")
        events=[]
        requests=[]
        exports=[]
        def fake(url, *, pasted_text=None):
            requests.append(url)
            return DATA if url==CUBE else {"title":"未能直接读取的项目","source_url":url,
                                            "source_status":"unavailable","items":[]}
        pane=UrlIntakePane(root, lambda: events.append("local"), analyzer=fake,
                           on_ai_review=lambda review: exports.append(review) or True)
        pane.pack(fill="both",expand=True)
        def wait_for_result():
            stop=time.monotonic()+4
            while pane.pending and time.monotonic()<stop:
                root.update()
                time.sleep(.02)
            self.assertFalse(pane.pending)
            root.update()

        try:
            root.update()
            pane.entry.focus_force()
            pane.focus_url()
            self.assertEqual(str(root.focus_get()),str(pane.entry))
            self.assertTrue(pane.intro.winfo_ismapped())
            self.assertFalse(pane.result_card.winfo_ismapped())
            self.assertFalse(pane.results.winfo_ismapped())
            self.assertEqual(pane.read.cget("text"),"读取项目")
            pane.url.set(CUBE)
            self.assertEqual(requests, [])
            pane.entry.event_generate("<Return>")
            wait_for_result()
            self.assertEqual(requests, [CUBE])
            self.assertEqual(pane.source_badge.get(),"本次公开网页")
            self.assertEqual(pane.primary_mode,"open")
            self.assertEqual(pane.primary_link.href,VIDEO)
            self.assertIn("先别买",pane.primary_note.get())
            self.assertEqual(str(pane.read.cget("style")),"TButton")
            self.assertFalse(pane.results.winfo_ismapped())
            self.assertEqual(len(pane.visible_result_actions),2)
            self.assertLess(pane.primary.winfo_rooty(), root.winfo_rooty()+root.winfo_height())
            self.assertLess(pane.ai_card.winfo_rooty(), root.winfo_rooty()+root.winfo_height())
            self.assertTrue(pane.preview_ai.winfo_ismapped())

            with patch("src.ui.link_actions.messagebox.askyesno",return_value=False), \
                 patch("src.ui.link_actions.webbrowser.open_new_tab") as browser:
                pane.primary.invoke()
                browser.assert_not_called()

            self.assertTrue(pane.begin_ai_review())
            self.assertEqual(len(exports),1)
            self.assertIn("prompt",exports[0])
            draft=pane.open_no_key_draft()
            draft.withdraw()
            self.assertTrue(draft.draft.get("1.0","end-1c"))
            draft.destroy()

            pane.toggle_advanced()
            root.update()
            self.assertTrue(pane.results.winfo_ismapped())
            pane.canvas.yview_moveto(1)
            self.assertGreater(pane.canvas.yview()[0],0)
            pane.url.set("https://github.com/example/missing")
            self.assertFalse(pane.advanced)
            pane.start()
            wait_for_result()
            self.assertEqual(pane.primary_mode,"paste")
            self.assertFalse(pane.visible_result_actions)
            self.assertEqual(pane.source_badge.get(),"未读取到公开正文")
            self.assertIn("打开原项目",pane.primary_note.get())
            self.assertEqual(events,[])
        finally:
            pane.close()
            root.destroy()


if __name__ == "__main__":
    result=unittest.TextTestRunner().run(unittest.TestSuite([ForegroundTests("exercise_tk")]))
    raise SystemExit(0 if result.wasSuccessful() else 1)
