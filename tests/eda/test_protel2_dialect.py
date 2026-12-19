"""Synthetic regressions for the header and rows observed in a real v2.0 export."""
import json
from pathlib import Path
import unittest

from src.eda.diagram import analyze, parse_protel2

ROOT = Path(__file__).resolve().parents[2] / "examples" / "eda"


def component(ref,part):
    # Empty FOOTPRINT and repeated key captions (different case) are normal.
    return "\n".join(["[", "DESIGNATOR", ref, "FOOTPRINT", "", "PARTTYPE",
                       part, "DESCRIPTION", "synthetic", "Designator", ref,
                       "Description", "synthetic", "", "*", "]"])


def sample(pad="12", active_part="ESP32-S3-WROOM-1"):
    return "\n".join([
        "PROTEL NETLIST 2.0",
        component("U1", active_part), component("J1", "Mock OLED header"),
        "(", "N_DATA ", "J1-3 Mock OLED header-SDA Passive ",
        f"U1-{pad} Long display description Passive ", ")",
        "(", "N_CLK ", "J1-4 Mock OLED header-SCL Passive ",
        "U1-17 Fake title, not evidence Passive ", ")"])


class NativeProtel2Tests(unittest.TestCase):
    def test_native_sda_change_and_scl_control(self):
        cap = json.loads((ROOT / "simulated" / "A.capture.json").read_text())
        mapping = json.loads((ROOT / "interface.json").read_text())
        for pad, expected in [("12", [8, 9]), ("18", [10, 9])]:
            payload = ("\ufeff" + sample(pad).replace("\n", "\r\n")).encode()
            record = analyze(payload, cap, mapping)
            self.assertEqual(record["evidence_kind"], "simulated")
            self.assertEqual([r["gpio"] for r in record["signals"]], expected)

    def test_exact_parttype_not_display_name(self):
        cap = json.loads((ROOT / "simulated" / "A.capture.json").read_text())
        mapping = json.loads((ROOT / "interface.json").read_text())
        wrong = sample(active_part="OTHER")
        wrong = wrong.replace("DESCRIPTION\nsynthetic", "DESCRIPTION\nESP32-S3-WROOM-1", 1)
        record = analyze(wrong.encode(), cap, mapping)
        self.assertEqual({r["reason"] for r in record["signals"]},
                         {"MODULE_IDENTITY_NOT_CONFIRMED"})

    def test_native_structural_failures(self):
        original = sample()
        for data in [
            original + "\n" + component("U1", "ESP32-S3-WROOM-1"),
            original.replace("DESCRIPTION\nsynthetic", "PARTTYPE\nother", 1),
            original.replace("\n*\n]", "\n]", 1),
            original.replace("Designator\nU1", "Designator\nU2", 1),
            original.replace("J1-3", "JX-3", 1),
            original.replace("U1-12 Long", "U1.12 Long", 1),
            original.replace("J1-3 Mock", "J1-3 another label\nJ1-3 Mock", 1),
            original[:-1],
        ]:
            with self.subTest(data=data), self.assertRaises(ValueError):
                parse_protel2(data)
