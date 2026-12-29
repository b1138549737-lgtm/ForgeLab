"""F04 acceptance: real captured A/B and real release bytes; mutations are disposable negative tests."""
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import os

from src.check.compatibility import check


ROOT = Path(__file__).resolve().parents[2]
EDA = ROOT / "examples" / "eda" / "evidence"
RELS = ROOT / "examples" / "firmware" / "releases"
DIAGRAM_A = EDA / "ForgeLab-A-20261219T100324017224Z"
DIAGRAM_B = EDA / "ForgeLab-B-20261219T100708549500Z"
RELEASE_A = RELS / "A-5993efde7d08"
RELEASE_B = RELS / "B-140f63d61fca"
BIN = "forgelab_display.bin"


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


@unittest.skipIf(not EDA.exists() and not RELS.exists() and os.getenv("FORGELAB_STRICT_FIXTURES")!="1", "需要未分发的原始 EDA 或固件证据")
class RealVectors(unittest.TestCase):
    def assert_signals(self, report, expected):
        self.assertEqual(len(report["signal_checks"]), 2)
        self.assertEqual({r["signal"]: (r["status"], r.get("diagram_gpio"), r.get("firmware_gpio"))
                          for r in report["signal_checks"]}, expected)

    def test_t1_true_match(self):
        result = check(DIAGRAM_A, RELEASE_A)
        self.assertEqual(result["overall"], "SCOPED_MATCH")
        self.assertEqual(result["evidence_kind"], "real")
        self.assertEqual(result["file_check"]["status"], "MATCH")
        self.assert_signals(result, {"SDA": ("MATCH", 8, 8), "SCL": ("MATCH", 9, 9)})
        self.assertIsNone(result["replacement"])
        self.assertIsInstance(result["next_action"], str)
        self.assertTrue(result["headline"])

    def test_t2_wrong_complete_release_and_then_recovery(self):
        wrong = check(DIAGRAM_B, RELEASE_A)
        self.assertEqual(wrong["overall"], "SIGNAL_CONFLICT")
        self.assertEqual(wrong["file_check"]["status"], "MATCH")
        self.assertEqual(wrong["evidence_kind"], "real")
        self.assert_signals(wrong, {"SDA": ("MISMATCH", 10, 8), "SCL": ("MATCH", 9, 9)})
        self.assertIsNone(wrong["replacement"], "Do not infer a replacement from a board label")
        with_candidate = check(DIAGRAM_B, RELEASE_A, candidates=(RELEASE_B,))
        self.assertEqual(with_candidate["overall"], "SIGNAL_CONFLICT")
        self.assertEqual(with_candidate["replacement"], RELEASE_B.name)
        fixed = check(DIAGRAM_B, RELEASE_B)
        self.assertEqual(fixed["overall"], "SCOPED_MATCH")
        self.assert_signals(fixed, {"SDA": ("MATCH", 10, 10), "SCL": ("MATCH", 9, 9)})
        self.assertNotEqual(wrong["input_revision"], fixed["input_revision"])
        self.assertIsNone(check(DIAGRAM_B, RELEASE_A, candidates=(RELEASE_A,))["replacement"])


@unittest.skipIf(not EDA.exists() and not RELS.exists() and os.getenv("FORGELAB_STRICT_FIXTURES")!="1", "需要未分发的原始 EDA 或固件证据")
class DisposableNegativeVectors(unittest.TestCase):
    def setUp(self):
        self.scratch = Path(self.enterContext(tempfile.TemporaryDirectory(
            dir=ROOT, prefix="forgelab-check-test-")))

    def package(self, name="copy", source=RELEASE_B):
        return Path(shutil.copytree(source, self.scratch / name))

    def diagram(self):
        return Path(shutil.copytree(DIAGRAM_B, self.scratch / "diagram"))

    def test_t3_same_name_substitution_marks_pins_not_evaluated(self):
        package = self.package()
        before = check(DIAGRAM_B, package)
        self.assertEqual(before["overall"], "SCOPED_MATCH")
        self.assertNotEqual((package / BIN).read_bytes(), (RELEASE_A / BIN).read_bytes())
        shutil.copyfile(RELEASE_A / BIN, package / BIN)
        result = check(DIAGRAM_B, package)
        self.assertEqual(result["overall"], "FILE_MISMATCH")
        self.assertEqual(result["file_check"]["status"], "MISMATCH")
        self.assertEqual(result["build_evidence_check"]["status"], "PORTABLE_CONSISTENT")
        self.assertEqual(len(result["signal_checks"]), 2)
        for row in result["signal_checks"]:
            self.assertEqual(row["status"], "NOT_EVALUATED")
            self.assertIsNone(row.get("firmware_gpio"))
        self.assertNotEqual(before["input_revision"], result["input_revision"])
        self.assertIsNone(result["replacement"])

    def test_t4_bare_bin_no_manifest(self):
        package = self.scratch / "bare"
        package.mkdir()
        shutil.copyfile(RELEASE_B / BIN, package / BIN)
        result = check(DIAGRAM_B, package)
        self.assertEqual(result["overall"], "UNKNOWN")
        self.assertEqual(result["file_check"]["status"], "UNKNOWN")
        self.assertIsNone(result["replacement"])
        self.assertNotIn("MATCH", {r["status"] for r in result["signal_checks"]})

    def test_t4_missing_build_provenance_does_not_erase_matching_bytes(self):
        package = self.package()
        (package / "portable-evidence.json").unlink()  # test-owned copy only
        result = check(DIAGRAM_B, package)
        self.assertEqual(result["overall"], "UNKNOWN")
        self.assertEqual(result["file_check"]["status"], "MATCH")
        self.assertEqual(result["build_evidence_check"]["status"], "UNKNOWN")
        self.assertNotIn("MATCH", {r["status"] for r in result["signal_checks"]})
        self.assertIsNone(result["replacement"])

    def test_edited_diagram_claim_is_not_evidence(self):
        diagram = self.diagram()
        original = check(diagram, RELEASE_B)
        self.assertEqual(original["overall"], "SCOPED_MATCH")
        path = diagram / "diagram.json"
        modified = read(path)
        modified["signals"][0]["gpio"] = 8
        write(path, modified)
        result = check(diagram, RELEASE_B)
        self.assertEqual(result["overall"], "UNKNOWN")
        self.assertEqual(result["file_check"]["status"], "MATCH")
        self.assertNotEqual(original["input_revision"], result["input_revision"])
        self.assertIsNone(result["replacement"])

    def test_edited_netlist_bytes_unbound_from_capture(self):
        diagram = self.diagram()
        raw = diagram / "export.net"
        raw.write_bytes(raw.read_bytes().replace(b"U1-18", b"U1-12", 1))
        result = check(diagram, RELEASE_B)
        self.assertEqual(result["overall"], "UNKNOWN")
        self.assertEqual(result["file_check"]["status"], "MATCH")
        self.assertNotIn("MATCH", {r["status"] for r in result["signal_checks"]})

    def test_artifact_relative_path_cannot_escape_package(self):
        package = self.package()
        shutil.copyfile(RELEASE_B / BIN, self.scratch / "outside.bin")
        path = package / "BuildManifest.json"
        result_doc = read(path)
        result_doc["artifact"]["relative_path"] = "../outside.bin"
        write(path, result_doc)
        result = check(DIAGRAM_B, package)
        self.assertNotEqual(result["file_check"]["status"], "MATCH")
        self.assertNotEqual(result["overall"], "SCOPED_MATCH")

    def test_unverified_replacement_is_not_recommended(self):
        candidate = self.package(name="WrongEvidence")
        (candidate / "portable-evidence.json").unlink()
        result = check(DIAGRAM_B, RELEASE_A, candidates=(candidate,))
        self.assertEqual(result["overall"], "SIGNAL_CONFLICT")
        self.assertIsNone(result["replacement"])

    def test_multiple_verified_paths_abstain_but_repeat_argument_dedups(self):
        second = self.package(name="TrueCopy")
        ambiguous = check(DIAGRAM_B, RELEASE_A, candidates=(RELEASE_B, second))
        self.assertEqual(ambiguous["overall"], "SIGNAL_CONFLICT")
        self.assertIsNone(ambiguous["replacement"])
        repeated = check(DIAGRAM_B, RELEASE_A, candidates=(RELEASE_B, RELEASE_B))
        self.assertEqual(repeated["replacement"], RELEASE_B.name)