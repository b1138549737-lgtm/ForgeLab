import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from tools.studio64 import novice107 as n


def simulated(seconds, outcome="pass", requests=0, hints=0):
    sheet = n.template("simulation", 107)
    sheet["tasks"]["package"].update(
        outcome=outcome, seconds=seconds, requests=requests, hints=hints, misclicks=2, backs=1)
    return sheet


class NoviceAcceptance(unittest.TestCase):
    def test_aggregate_and_pending(self):
        result = n.summarize([
            simulated(1), simulated(2, requests=1), simulated(4, hints=2),
            simulated(9, "fail"), n.template("simulation", 107)])
        for phrase in ("独立成功 1/4（25%）", "有求助或提示后成功 2", "失败 1　未测 1",
                       "总耗时 16 秒　中位 3 秒", "误点 8　返回 4　求助 1　提示 2", "切板重开　未测 5"):
            self.assertIn(phrase, result)

    def test_separate_empty_human_and_build(self):
        result = n.summarize([n.template("human", 107), n.template("simulation", 106), simulated(10)])
        self.assertIn("107 · 真人首次体验 · 1 份记录\n程序核对　未测 1", result)
        self.assertIn("106 · 模拟走查 · 1 份记录\n程序核对　未测 1", result)
        self.assertEqual(result.count("独立成功"), 1)
        self.assertIn("不能证明硬件可用", result)

    def test_reject_invalid_values(self):
        for field, value in (("seconds", 0), ("seconds", True), ("misclicks", -1),
                             ("backs", 1.2), ("requests", None), ("outcome", "pending"),
                             ("outcome", "unknown"), ("name", "private")):
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                sheet = simulated(10)
                sheet["tasks"]["package"][field] = value
                n.validate(sheet)

    def test_cli_no_overwrite_or_leaks(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as output:
            path = Path(folder) / "private.json"
            new = ["new", "simulation", str(path), "--build", "107"]
            n.main(new)
            self.assertEqual(json.loads(path.read_text(encoding="utf8")), n.template("simulation", 107))
            data = json.dumps(simulated(10))
            path.write_text(data, encoding="utf8")
            with redirect_stderr(io.StringIO()) as errors:
                with self.assertRaises(SystemExit):
                    n.main(new)
                n.main(["report", str(path)])
                self.assertIn("独立成功 1/1", output.getvalue())
                with self.assertRaises(SystemExit):
                    n.main(["report", str(path), str(path)])
                for bad in ('{"mode":"simulation",' + data[1:], '{"private":1,' + data[1:]):
                    path.write_text(bad, encoding="utf8")
                    with self.assertRaises(SystemExit):
                        n.main(["report", str(path)])
                self.assertNotIn("private", errors.getvalue())
