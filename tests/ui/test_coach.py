"""Offline workflow and persistence checks; no model calls or physical operations."""
import json
from pathlib import Path
import tempfile
import tkinter as tk
import unittest
from unittest.mock import patch

from src.ui.journal import Journal, STEPS
from src.ui.preview import Workbench
from src.ui.url_intake_view import run_intake


class JournalTests(unittest.TestCase):
    def test_complete_existing_package(self):
        j = Journal()
        for _ in range(8):
            self.assertNotEqual(j.key, "build")
            j.choose(0)
        self.assertEqual(j.key, "result")
        with self.assertRaises(ValueError):
            j.choose(0)
        j.notes["result"] = "重启后仍能显示计时"
        j.choose(0)
        self.assertEqual(j.key, "finish")

    def test_different_entries(self):
        for first, target in enumerate(["plan", "board", "release", "trouble"]):
            j = Journal()
            j.choose(first)
            self.assertEqual(j.key, target)

    def test_black_screen_and_retry(self):
        j = Journal()
        for index in (3, 0, 0, 0, 1):
            j.choose(index)
        self.assertEqual(j.key, "symptom")
        self.assertNotIn("plan", j.path)
        self.assertIn("黑", j.prompt())

    def test_inventory(self):
        j = Journal()
        j.choose(0)
        j.choose(0)
        j.add_lines("小屏\t×1\n板子 1\n小屏 ×1\n")
        self.assertEqual(len(j.parts), 2)
        with self.assertRaises(ValueError):
            j.choose(0)
        with self.assertRaises(ValueError):
            j.add_lines("新零件\n" + "a"*241)
        self.assertEqual(len(j.parts), 2)
        for part in j.parts:
            part[1] = "已备齐"
        j.choose(0)
        self.assertEqual(j.key, "board")

    def test_restore_and_invalid(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "时钟.json"
            j = Journal(notes={"start":"演示"})
            j.choose(2)
            p.write_text(j.dumps(), encoding="utf8")
            self.assertEqual(Journal.load(p), j)
            for data in ({"path":["start", "finish"]}, {"path":["start", []]},
                         {"parts":[["显示器", "已验证"]]}, {"notes":{"start":123}}):
                p.write_text(json.dumps({**json.loads(j.dumps()), **data}), encoding="utf8")
                with self.assertRaises(ValueError):
                    Journal.load(p)

    def test_each_step_reachable(self):
        visited = set()
        todo = ["start"]
        while todo:
            k = todo.pop()
            if k not in visited:
                visited.add(k)
                todo.extend(d for _,d in STEPS[k].choices)
        self.assertEqual(visited, set(STEPS))


class CoachTests(unittest.TestCase):
    def setUp(self):
        self.win = tk.Tk()
        self.win.withdraw()
        self.ui = Workbench(self.win, public_demo=True)
        self.coach = self.ui.coach
        self.win.update()

    def tearDown(self):
        self.ui.close()

    def test_source_attachment_and_invalidation(self):
        u, c = self.ui.url_intake, self.coach
        u.render(run_intake("", "V2.0 物料清单：开发板，OLED 屏幕。固件 app.bin"))
        self.assertIn("web", c.inputs())
        self.assertFalse(c.attached)
        c.attach("web")
        self.assertIn("web", c.attached)
        c.ask_here()
        self.assertIn("线索", self.ui.help.draft.get("1.0", "end-1c"))
        self.assertIsNone(self.ui.help.run)
        u.discard()
        self.assertFalse(c.attached)
        self.assertFalse(self.ui.help.draft.get("1.0", "end-1c"))

    def test_journal_roundtrip_and_avoid_overwrite(self):
        c = self.coach
        c.note.set("小名牌")
        c.advance(0)
        c.advance(0)
        c.item.set("演示屏 1")
        c.part()
        c.part(0)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "进度.json"
            with patch("src.ui.coach.filedialog.asksaveasfilename",return_value=str(p)):
                self.assertTrue(c.save())
                c.reset()
                with patch("src.ui.coach.filedialog.askopenfilename",return_value=str(p)):
                    c.resume()
                self.assertEqual(c.book.parts, [["演示屏 1", "还缺"]])
                self.assertEqual(c.book.notes["start"], "小名牌")
                self.assertFalse(c.attached)
                p.write_text("{}",encoding="utf8")
                with patch("src.ui.coach.messagebox.showerror"):
                    self.assertFalse(c.save())
                self.assertEqual(p.read_text(), "{}")

    def test_actual_stage_draft(self):
        c = self.coach
        c.advance(3)
        c.advance(0)
        c.note.set("没有看到完成提示")
        c.ask_here()
        self.assertIn("没有看到完成提示", self.ui.help.draft.get("1.0","end-1c"))
        self.ui.return_from_help()
        self.assertEqual(self.ui.tabs.select(), str(c))
        c.advance(1)
        self.assertEqual(c.book.key, "error")
        self.assertFalse(self.ui.help.draft.get("1.0","end-1c"))

    def test_review_materials_from_author_and_ai(self):
        u, c = self.ui.url_intake, self.coach
        u.render(run_intake("", "项目 V2.0 物料清单：开发板，OLED 屏幕。"))
        c.attach("web")
        c.advance(0)
        c.advance(0)
        with patch.object(c, "paste_list") as editor:
            c.suggest_parts()
            self.assertIn("OLED", editor.call_args.args[0])
            c.ask_here()
            self.ui.help._answer("显示屏 ×1")
            self.ui.answer_to_parts()
            self.assertEqual(editor.call_args.args[0], "显示屏 ×1")
            self.assertEqual(c.book.parts, [])
            self.assertEqual(self.ui.tabs.select(), str(c))
