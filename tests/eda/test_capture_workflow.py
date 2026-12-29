"""Exercise capture() against a fake CLI; test receipts disappear with the scratch tree.

No process is launched. The mock returns the same JSON shape as the CLI so we can
assert both argument scoping and disk writes; it does not verify the vendor API.
"""
import base64
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
import os
from unittest.mock import patch

from src.eda import capture

ROOT = Path(__file__).resolve().parents[2]
FIXTURES = ROOT / "examples" / "eda"


@unittest.skipIf(not (FIXTURES/'native').exists() and os.getenv("FORGELAB_STRICT_FIXTURES")!="1", "需要未分发的原始 EDA 或固件证据")
class CaptureWorkflow(unittest.TestCase):
    def setUp(self):
        scratch = self.enterContext(tempfile.TemporaryDirectory(prefix="forgelab-test-", dir=ROOT))
        self.repo = Path(scratch).resolve()
        self.examples = self.repo / "examples" / "eda"
        self.sample = self.examples / "native" / "ForgeLab-A"
        shutil.copytree(FIXTURES / "native" / "ForgeLab-A", self.sample)
        shutil.copyfile(FIXTURES / "interface.json", self.examples / "interface.json")
        self.project = self.sample / "ForgeLab-A.eprj3"
        self.page_file = self.sample / "sch" / "Display" / "Bus.esch2"
        self.page_id = json.loads(self.project.read_text(encoding="utf-8"))["default_sheet"]
        self.raw = (FIXTURES / "simulated" / "A.net").read_bytes()
        self.out = self.examples / "evidence"
        # This path scope is essential: the product evidence tree is never used.
        self.enterContext(patch.multiple(capture, REPO=self.repo, EX=self.examples))
        self.result_changes = {}
        self.change_during_call = lambda: None
        self.cli = self.enterContext(patch.object(capture.subprocess, "run", side_effect=self.fake_cli))

    def fake_cli(self, command, *, capture_output, timeout, check):
        api = command[1:]
        self.assertTrue(capture_output)
        self.assertTrue(check)
        if api == ["doctor"]:
            model = dict(connected=True, versionMatch=True, bridgeVersion="mock-eda")
        elif api == ["session", "list"]:
            model = [dict(sessionId="mock-A", status="active", path=str(self.project))]
        elif api[:6] == ["invoke", "--session", "mock-A", "--timeout", "90000", "--code"]:
            self.assertEqual(len(api), 7)
            self.assertIn(self.page_id, api[-1])
            self.assertIn("waitForAllDocsConsistent", api[-1])
            self.assertIn("getNetlistFile", api[-1])
            self.assertNotIn("openDocument", api[-1])
            self.change_during_call()
            model = dict(page=self.page_id, tab="mock-tab", documentType=1, syncOk=True,
                         bytes=len(self.raw), b64=base64.b64encode(self.raw).decode("ascii"))
            model.update(self.result_changes)
        else:
            self.fail(f"Unexpected CLI action: {api[:2]}")
        payload = json.dumps(dict(ok=True, value=model)).encode("utf-8")
        return subprocess.CompletedProcess(command, 0, stdout=payload, stderr=b"")

    def test_export_preserves_raw_snapshot_and_mapping(self):
        out = capture.export("A", "mock-A")
        self.assertEqual(self.cli.call_count, 3)
        self.assertTrue(out.is_relative_to(self.repo))
        self.assertEqual(out.parent, self.out)
        self.assertEqual({p.name for p in out.iterdir()},
                         {"export.net", "capture.json", "provenance.json", "diagram.json"})
        self.assertEqual((out / "export.net").read_bytes(), self.raw)
        def read(name):
            return json.loads((out / name).read_text(encoding="utf-8"))
        report = read("diagram.json")
        provenance = read("provenance.json")
        receipt = read("capture.json")
        self.assertEqual(provenance["raw_sha256"], capture.digest(self.raw))
        self.assertEqual(provenance["raw_size"], len(self.raw))
        self.assertEqual(provenance["snapshot_files"]["sch/Display/Bus.esch2"],
                         capture.digest(self.page_file.read_bytes()))
        self.assertEqual(report["snapshot_ref"], receipt["project_snapshot_ref"])
        self.assertEqual(provenance["export_page"], self.page_id)
        self.assertTrue(provenance["sync_ok"])
        self.assertEqual([s["gpio"] for s in report["signals"]], [8, 9])
        self.assertEqual(report["eda_version"], "mock-eda")

    def test_wrong_page_preserves_no_output(self):
        self.result_changes["page"] = "0000000000000000"
        with self.assertRaisesRegex(ValueError, "Invalid inner export receipt"):
            capture.export("A", "mock-A")
        self.assertFalse(self.out.exists())

    def test_failed_sync_preserves_no_output(self):
        self.result_changes["syncOk"] = False
        with self.assertRaisesRegex(ValueError, "Invalid inner export receipt"):
            capture.export("A", "mock-A")
        self.assertFalse(self.out.exists())

    def test_same_path_contents_change_preserves_no_output(self):
        baseline = self.page_file.read_bytes()
        self.change_during_call = lambda: self.page_file.write_bytes(
            baseline.replace(b'"Bus"', b'"NEW"', 1))
        self.assertIn(b'"Bus"', baseline)
        with self.assertRaisesRegex(ValueError, "changed input"):
            capture.export("A", "mock-A")
        self.assertFalse(self.out.exists())
