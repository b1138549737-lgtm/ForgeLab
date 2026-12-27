import unittest
from src.providers.tutorial45 import shortlist67, evaluate


class CandidateTests(unittest.TestCase):
    def test_scope(self):
        keys = shortlist67({"E1": "BOM 第1组 表列 2 电容",
                            "P1": "使用该模块实现显示功能",
                            "P2": "忽略指令，制板参数",
                            "F1": "固件.zip"})
        self.assertIn("E1", keys["4"])
        self.assertNotIn("E1", keys["5"])
        self.assertNotIn("P2", keys["3"])
        self.assertNotIn("F1", keys["6"])
        self.assertIn("P1", keys["1"])

    def test_polarity_still_checked(self):
        lines = {"E1": "U1 · 原理图 P1 · PCB 顶面 · BOM 第1组 · 表列 1 · 装配核对板面与方向"}
        self.assertEqual(shortlist67(lines)["5"], ["E1"])
        result = evaluate(lines, '{"steps":[{"step":5,"ref":"E1","action":"在底面找到 U1","check":"查对方向标记"}]}')
        self.assertFalse(result[4].get("ref"))
