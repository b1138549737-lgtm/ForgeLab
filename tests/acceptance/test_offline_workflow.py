"""Cross-layer F10 acceptance using self-generated non-firmware fixtures.

Real T1/T2 are separately verified by tests/check. This suite is portable and
never sends traffic, builds firmware or treats simulated cases as attestation.
"""
from copy import deepcopy
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
import unittest
from unittest.mock import Mock, patch

from examples.public.make_demo import create_demo, verify
from src.check.compatibility import check
from src.environment.diagnostics import inspect_environment
from src.help.summary import build_draft
from src.providers.compatible import ProviderError, complete


class OfflineWorkflow(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parent
        self.work = Path(self.enterContext(TemporaryDirectory(dir=scratch)))
        self.demo = create_demo(self.work / "演示 证据")
        self.report = check(self.demo / "Diagram-B", self.demo / "Package-A")

    def test_public_judge_matrix_is_reproducible_and_not_real(self):
        states = verify(self.demo)
        self.assertEqual(
            {key: row["overall"] for key, row in states.items()},
            {"T1": "SCOPED_MATCH", "T2": "SIGNAL_CONFLICT",
             "T2-recheck": "SCOPED_MATCH", "T3": "FILE_MISMATCH", "T4": "UNKNOWN"},
        )
        self.assertTrue(all(row["evidence_kind"] in {"simulated", "mixed"} for row in states.values()))
        self.assertFalse(any(child.suffix.lower() in {".exe", ".bin", ".hex", ".uf2"}
                             for child in self.demo.rglob("*")))

    def test_help_uses_only_scoped_status_and_does_not_probe_or_send(self):
        before = deepcopy(self.report)
        self.report["private_path"] = r"C:\Users\DemoUser\private"
        self.report["signal_checks"][0]["diagram_refs"] = ["do-not-copy-raw-reference"]
        with patch("socket.getaddrinfo", side_effect=AssertionError("network in offline path")) as dns, \
                patch("src.environment.diagnostics._bounded_probes",
                      side_effect=AssertionError("environment probe in package path")) as probe:
            environment = inspect_environment(intent="package")
            context = {"report": self.report, "environment": environment}
            draft = build_draft(context, target="ai",
                                symptom="屏幕不亮。\nAPI Key: MOCK_SECRET_DO_NOT_TRANSMIT")
            self.assertIn("模拟", draft)
            self.assertIn("GPIO10", draft)
            self.assertIn("GPIO8", draft)
            self.assertNotIn("DemoUser", draft)
            self.assertNotIn("MOCK_SECRET", draft)
            self.assertNotIn("do-not-copy", draft)
            dns.assert_not_called()
            probe.assert_not_called()
        self.assertEqual(self.report["overall"], before["overall"])
        self.assertEqual(self.report["input_revision"], before["input_revision"])

    def test_permission_failure_and_cancellation_do_not_modify_report(self):
        before = deepcopy(self.report)
        text = build_draft({"report": self.report}, target="ai", symptom="屏幕不亮。")
        key = "mock-only-fake-value"
        base = "https://api.deepseek.com"
        agent = "mock-model"
        stop = Event()
        stop.set()
        network = Mock(return_value=(200, b'{"model":"mock-model","choices":[{"message":{"content":"review the evidence"}}]}'))
        with patch("socket.getaddrinfo", side_effect=AssertionError("real DNS in mock tests")) as dns:
            for kwargs in ({"confirmed": False}, {"confirmed": True, "cancel": stop}):
                with self.assertRaises(ProviderError):
                    complete(base, agent, text, key, transport=network, **kwargs)
            network.assert_not_called()
            result = complete(base, agent, text, key, transport=network, confirmed=True)
            self.assertEqual(result["model"], "mock-model")
            network.assert_called_once()
            body = json.loads(network.call_args.args[2])
            self.assertEqual(body["messages"][-1]["content"], text)
            self.assertNotIn(key, repr(body))
            for status in (401, 402, 429, 302):
                with self.subTest(status=status), self.assertRaises(ProviderError):
                    complete(base, agent, text, key, confirmed=True, transport=lambda *args: (status, b"not shown"))
            dns.assert_not_called()
        self.assertEqual(self.report, before)


if __name__ == "__main__":
    unittest.main()
