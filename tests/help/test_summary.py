import unittest
from unittest.mock import patch
from src.help.summary import build_draft, redact, MARK


class TestHelp(unittest.TestCase):
    def test_offline_empty_and_distinct_audiences(self):
        with patch("socket.getaddrinfo",side_effect=AssertionError), patch("builtins.open",side_effect=AssertionError):
            self.assertIn("未载入",build_draft())
            self.assertIn("项目作者",build_draft())
            self.assertIn("区分已知事实",build_draft(target="ai"))

    def test_scope_no_cross_project_or_raw_inputs(self):
        r={"overall":"SIGNAL_CONFLICT","evidence_kind":"simulated","file_check":{"status":"MATCH"},
           "build_evidence_check":{"status":"PORTABLE_CONSISTENT"},
           "signal_checks":[{"signal":"SDA","status":"MISMATCH","diagram_gpio":4,"firmware_gpio":5,"reason":"SECRET_RAW"}],
           "selected_inputs":{"path":"SECRET_RAW"},"next_action":"SECRET_RAW"}
        text=build_draft({"report":r,"intake":{"items":[{"title":"工程选择","status":"found"}]}})
        for x in ("模拟","引脚冲突","GPIO4","GPIO5","不证明整板"):
            self.assertIn(x,text)
        for x in ("SECRET_RAW","工程选择","资料清点"):
            self.assertNotIn(x,text)

    def test_inventory_omits_paths_unknown_labels(self):
        text=build_draft({"intake":{"requires_selection":True,"root_name":"secret","items":[
            {"title":"源码入口","status":"candidate","evidence":["secret"]},{"title":"secret","status":"bad"}]},
            "environment":{"tools":[{"id":"keil","status":"FOUND_UNVERIFIED","path":"secret"}]}})
        self.assertNotIn("secret",text)
        for x in ("多个工程","源码入口","Keil","候选"):
            self.assertIn(x,text)

    def test_redaction(self):
        text="症状：黑屏\nsecret=abcd\nbearer abc123\nfoo@example.com\nC:\\Users\\DemoUser\\firmware.bin\n/home/other/file\n"+chr(96)*3+"private source"+chr(96)*3+"\n-----BEGIN PRIVATE KEY-----\nPEM\n-----END PRIVATE KEY-----\nuri https://foo.io/a\n手机号 13800138000\nkeytoken"
        output=redact(text,"keytoken")
        for x in ("abcd","abc123","example.com","DemoUser","/home","private source","PEM","foo.io","1881234","keytoken"):
            self.assertNotIn(x,output)
        self.assertIn("黑屏",output)
        self.assertIn(MARK,output)
        self.assertEqual(redact(output,"keytoken"),output)

    def test_no_unbounded_inputs_or_unknown_audience(self):
        for size in (8001,32001):
            with self.assertRaises(ValueError):
                redact("x"*size)
        with self.assertRaises(ValueError):
            build_draft(target="publish")


if __name__ == "__main__":
    unittest.main()
