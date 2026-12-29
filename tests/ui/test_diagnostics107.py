from concurrent.futures import ThreadPoolExecutor
import unittest
from unittest.mock import mock_open, patch

from src.ui import diagnostics107 as diag


class DiagnosticsTests(unittest.TestCase):
    def setUp(self):
        diag.clear()
        self.addCleanup(diag.clear)

    def test_bridge(self):
        from src.ui.workshop import Bridge
        from unittest.mock import Mock
        host=object.__new__(Bridge)
        host._projects=Mock()
        host._projects.save.side_effect=ValueError('concurrent')
        self.assertEqual(host.workspace_save(1,'secret',{})['code'],'concurrent')
        self.assertIn('并发冲突 1 次',host.diagnostic_report107())
        self.assertNotIn('secret',host.diagnostic_report107())
        self.assertNotIn('并发冲突 1 次',host.diagnostic_clear107())

    def test_session_and_reset(self):
        empty = diag.report()
        self.assertIn("当前会话", empty)
        self.assertIn("异常中断", empty)
        for event in ("desktop_page", "workspace_open", "workspace_save",
                      "frontend_load", "backup", "restore"):
            self.assertTrue(diag.record(event, 3))
        self.assertEqual(diag.report().count("共 1 次，失败 0 次"), 6)
        diag.clear()
        self.assertEqual(diag.report(), empty)

    def test_no_free_text(self):
        private = r"C:\Users\private\token-secret"
        self.assertFalse(diag.record(private))
        self.assertFalse(diag.record([]))
        for failure in (private, True, "timeout", "io", "interrupted"):
            diag.record("backup", 2, failure)
        text = diag.report()
        self.assertNotIn(private, text)
        self.assertIn("备份：共 5 次，失败 5 次", text)
        self.assertIn("其他失败 2 次", text)
        self.assertIn("超时 1 次", text)
        self.assertIn("读写错误 1 次", text)
        self.assertIn("异常中断 1 次", text)

    def test_invalid_times(self):
        for value in (True, -1, "secret", None, float("nan"), float("inf"), 10**400):
            self.assertFalse(diag.record("restore", value))
        self.assertIn("恢复：暂无记录", diag.report())

    def test_recent_times_and_total_counts(self):
        diag.record("restore", 500, "invalid")
        for _ in range(128):
            diag.record("restore", 2.5)
        text = diag.report()
        self.assertIn("恢复：共 129 次，失败 1 次", text)
        self.assertIn("平均 2.5 毫秒，最长 2.5 毫秒", text)

    def test_parallel_record(self):
        def worker(_):
            for _ in range(100):
                diag.record("frontend_load", 12, "timeout")
                diag.report()

        with ThreadPoolExecutor(max_workers=8) as pool:
            list(pool.map(worker, range(8)))
        self.assertIn("加载前端：共 800 次，失败 800 次（超时 800 次）", diag.report())

    def test_version_metadata(self):
        for raw, result in ((b"107\r\n", "107"), (b"107\nsecret", "未知"),
                            (b"\xff", "未知")):
            with patch.object(diag.Path, "open", mock_open(read_data=raw)):
                self.assertEqual(diag._version("PREVIEW", r"[0-9]{1,6}"), result)
        with patch.object(diag.Path, "open", side_effect=OSError("private")):
            self.assertEqual(diag._version("PREVIEW", r"[0-9]{1,6}"), "未知")
