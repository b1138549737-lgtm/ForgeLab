import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from tools.studio64 import release107 as release


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.folder = self.root / "dist/Studio107"
        self.stage = self.folder / "ForgeLab"
        self.archive = self.folder / "ForgeLab-Windows-x64.zip"
        self.setup = self.folder / "ForgeLab-Setup.exe"
        self.report = self.folder / "SHA256SUMS.json"
        self.files = {
            "ForgeLab.exe": b"stub", "_internal/VERSION": b"0.3.0",
            "_internal/PREVIEW": b"107", "_internal/src/ui/components64.NOTICE": b"notice",
            "ThirdParty/frontend107.NOTICE": b"notice", "_internal/src/ui/frontend107.js": b"js",
            "_internal/src/ui/frontend107.css": b"css", "ThirdParty/ForgeLab-LICENSE.txt": b"license",
            "ThirdParty/Python-LICENSE.txt": b"license",
            "_internal/private-fixture.txt": b"fake-personal-content",
        }
        for name in ("VERSION", "PREVIEW"):
            (self.root / name).write_bytes(self.files["_internal/" + name])
        for name, data in self.files.items():
            path = self.stage / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        self.pack()
        self.run_mock = self.enterContext(patch.object(release.subprocess, "run"))

    def pack(self):
        with zipfile.ZipFile(self.archive, "w", zipfile.ZIP_DEFLATED) as package:
            for name, data in self.files.items():
                package.writestr(name, data)
        payload = self.archive.read_bytes()
        self.setup.write_bytes(b"fake" + len(payload).to_bytes(4, "little") + payload + b"end")

    def test_success_repeat_and_privacy(self):
        release.verify(self.root)
        self.run_mock.assert_called_once()
        self.assertEqual(self.run_mock.call_args.args[0], [str(self.setup), "--verify"])
        text = self.report.read_text()
        for value in ("private-fixture", "fake-personal-content", self.root.name):
            self.assertNotIn(value, text)
        report = json.loads(text)
        self.assertEqual(report["authenticode"], "unchecked")
        self.assertEqual(report["sha256"][self.archive.name],
                         hashlib.sha256(self.archive.read_bytes()).hexdigest())
        release.verify(self.root)
        self.assertEqual(self.report.read_text(), text)

    def test_bad_version(self):
        for value in ("../107", "0107x"):
            (self.root / "PREVIEW").write_text(value)
            with self.assertRaises(release.ReleaseError):
                release.verify(self.root)
        self.run_mock.assert_not_called()

    def test_wrong_staged_preview(self):
        self.files["_internal/PREVIEW"] = b"106"
        (self.stage / "_internal/PREVIEW").write_bytes(b"106")
        self.pack()
        with self.assertRaises(release.ReleaseError):
            release.verify(self.root)
        self.run_mock.assert_not_called()

    def test_zip_mismatch(self):
        original = self.files.copy()
        for key in ("ForgeLab.exe", "extra", "../outside", "forgelab.EXE", None):
            with self.subTest(key=key):
                self.files = original.copy()
                if key:
                    self.files[key] = b"diff"
                else:
                    del self.files["ForgeLab.exe"]
                self.pack()
                with self.assertRaises(release.ReleaseError):
                    release.verify(self.root)
        self.run_mock.assert_not_called()
        self.assertFalse(self.report.exists())

    def test_wrong_installer(self):
        self.setup.write_bytes(b"wrong")
        with self.assertRaises(release.ReleaseError):
            release.verify(self.root)
        self.run_mock.assert_not_called()

    def test_timeout_or_failure_preserves_report(self):
        self.report.write_bytes(b"old")
        for error in (subprocess.TimeoutExpired("fake", 180), subprocess.CalledProcessError(1, "fake")):
            self.run_mock.side_effect = error
            with self.assertRaises(subprocess.SubprocessError):
                release.verify(self.root)
            self.assertEqual(self.report.read_bytes(), b"old")

    def test_existing_report_never_overwritten(self):
        self.report.write_bytes(b"old")
        with self.assertRaises(release.ReleaseError):
            release.verify(self.root)
        self.assertEqual(self.report.read_bytes(), b"old")

    def test_mutation_during_verify(self):
        self.run_mock.side_effect = lambda *a, **kw: self.setup.write_bytes(b"changed")
        with self.assertRaises(release.ReleaseError):
            release.verify(self.root)
        self.assertFalse(self.report.exists())

    @patch.dict("os.environ", SystemRoot="Windows")
    def test_signature_required(self):
        self.run_mock.side_effect = subprocess.CalledProcessError(1, "fake")
        with self.assertRaises(subprocess.CalledProcessError):
            release.verify(self.root, True)
        self.assertFalse(self.report.exists())
        self.run_mock.reset_mock(side_effect=True)
        release.verify(self.root, True)
        self.assertEqual(self.run_mock.call_count, 3)
        self.assertEqual(json.loads(self.report.read_text())["authenticode"], "valid")
