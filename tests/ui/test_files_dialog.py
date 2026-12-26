"""Test file associations, local privacy and in-place interactions offline."""
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from src.ui.files_dialog import BOARD, MAIN, LocalInventory
from src.ui.preview import Workbench
from src.web_intake import _snapshot


def inventory():
    return LocalInventory.from_scan(Path("private-local-folder"),{"items":[
        dict(title=BOARD,status="missing",evidence=[]),
        dict(title=MAIN,status="candidate",evidence=["sub1/Project.hex","sub2/Project.hex","../not-local"]),
        dict(title="语音固件 · CI-03T",status="candidate",evidence=["local-ci.bin"]),
        dict(title="语音固件 · SU-03T1",status="candidate",evidence=["local-su.bin"])]})


class InventoryTests(unittest.TestCase):
    def test_no_implicit_choice(self):
        for report in [{},dict(requires_selection=True,projects=["A","B"],items=[{"title":MAIN}])]:
            with self.assertRaises(ValueError):
                LocalInventory.from_scan(Path("test"),report)

    def test_selection_and_voice_order(self):
        inv=inventory()
        self.assertIn("特征不同",inv.summary(0,"",False))
        self.assertIn("先在准备材料",inv.summary(3,"",True))
        self.assertEqual(len(inv.matching(3,"")[0][2]),2)
        for voice in ["CI-03T","SU-03T1"]:
            self.assertEqual([r[0] for r in inv.matching(3,voice)],[MAIN,"语音固件 · "+voice])


class InteractionTests(unittest.TestCase):
    def setUp(self):
        root=tk.Tk()
        root.withdraw()
        host=Workbench(root,public_demo=True)
        self.addCleanup(host.close)
        self.s=host.studio
        self.s.load(_snapshot("offline"))
        self.s.inventory=inventory()
        self.s.view()

    def test_in_place_update(self):
        s=self.s
        canvas=s.canvas
        toggle=s.tiles[0][1]
        toggle.invoke()
        self.assertIs(s.canvas,canvas)
        self.assertEqual(toggle.cget("text"),"✓")
        self.assertIn("1 / 27",s.progress_label.cget("text"))
        self.assertIn("1/11",s.phase_button.cget("text"))
        toggle.invoke()
        self.assertFalse(s.checked)
        self.assertEqual(toggle.cget("text"),"○")
        s.dirty=False

    def test_local_only(self):
        s=self.s
        self.assertIn("缺失",s.local_clue("2.2"))
        self.assertIn("2 份",s.local_clue("4.2"))
        self.assertFalse(s.local_clue("4.3"))
        s.configure_project("CI-03T",False)
        self.assertIn("local-ci.bin",s.local_clue("4.3"))
        s.configure_project("SU-03T1",False)
        self.assertIn("local-su.bin",s.local_clue("4.3"))
        self.assertFalse(s.checked)
        with tempfile.TemporaryDirectory() as tmp:
            dest=Path(tmp)/"progress.json"
            with patch("src.ui.studio.filedialog.asksaveasfilename",return_value=str(dest)):
                self.assertTrue(s.save())
            for private in ("private-local-folder","local-su.bin","sub1"):
                self.assertNotIn(private,s.plan["prompt"]+dest.read_text(encoding="utf8"))
            s.restore(s.data,s.read_record(dest))
            self.assertIsNone(s.inventory)
            s.inventory=inventory()
            s.load(_snapshot("again"))
            self.assertIsNone(s.inventory)
