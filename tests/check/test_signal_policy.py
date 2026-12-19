"""Reason-level F04 coverage; intentionally synthetic signal states."""
import unittest
from src.check.compatibility import evaluate_signals


class SignalPolicy(unittest.TestCase):
    def test_known_sda_conflict_survives_ambiguous_scl(self):
        rows = evaluate_signals(
            {"SDA": {"state": "known", "gpio": 10},
             "SCL": {"state": "ambiguous", "gpio": None, "reason": "NON_UNIQUE_ROUTE"}},
            {"SDA": 8, "SCL": 9},
        )
        status = {row["signal"]: row["status"] for row in rows}
        self.assertEqual(status, {"SDA": "MISMATCH", "SCL": "UNKNOWN"})

    def test_disabled_gate_does_not_read_firmware_signals(self):
        rows = evaluate_signals({"SDA": {"state": "known", "gpio": 10}},
                                {"SDA": 8, "SCL": 9}, enabled=False)
        self.assertEqual({row["signal"]: row["status"] for row in rows},
                         {"SDA": "NOT_EVALUATED", "SCL": "NOT_EVALUATED"})
        self.assertTrue(all(row.get("firmware_gpio") is None for row in rows))
