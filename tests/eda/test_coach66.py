import json
import tempfile
import unittest
from pathlib import Path
from src.eda.coach66 import load_boards, snapshot66


def sample():
    return dict(name="demo", border="M0 0L10 0L10 10Z", layers={"1": [[1, "M0 0L10 10"]]},
                points=[dict(ref="C1", side="T", x=0, y=0,
                             pads=[["1", 1, 0, 0, "RECT", 1, 1, 0]])],
                lines=[dict(refs=["C1"], qty=1, model="demo")])


class BoardSnapshotTest(unittest.TestCase):
    def test_import_independent(self):
        e = snapshot66(sample())
        self.assertEqual(e["origin66"], "snapshot")
        self.assertFalse(e["links57"][0]["linked"])
        self.assertEqual(len(e["view59"]["pads"]["C1"]), 1)

    def test_reject_invalid_assets(self):
        for path in ["<svg onload=bad>", "M0 0L1 0Z<script>", "M0 1e85"]:
            board = sample()
            board["border"] = path
            with self.assertRaises(ValueError):
                snapshot66(board)
        board = sample()
        board["points"][0]["pads"][0][2] = float("nan")
        with self.assertRaises(ValueError):
            snapshot66(board)

    def test_scope(self):
        a, b = sample(), sample()
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)/"board.json"
            p.write_text(json.dumps([a, b]))
            with self.assertRaises(ValueError):
                load_boards(p)
            b["name"] = "second"
            p.write_text(json.dumps([a, b]))
            self.assertEqual(len(load_boards(p)), 2)
        a["lines"][0]["qty"] = 2
        self.assertTrue(snapshot66(a)["issues"])
