import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from src.ui.model import demo_packages, diagram_preview, package_preview

REPO = Path(__file__).resolve().parents[2]


class PreviewTests(unittest.TestCase):
    def test_read_only_real_releases(self):
        packages = demo_packages(REPO)
        if not packages:
            self.skipTest("real example build outputs not present")
        for package in packages:
            with self.subTest(name=package.name):
                result = package_preview(package)
                self.assertEqual(result.result["file_check"], "MATCH")
                self.assertEqual(result.result["build_evidence_check"], "PORTABLE_CONSISTENT")
                self.assertEqual(result.result["evidence_kind"], "real")

    def test_same_path_size_mtime_detected(self):
        packages = demo_packages(REPO)
        if not packages:
            self.skipTest("real example build outputs not present")
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            dest = Path(folder)
            for child in packages[0].iterdir():
                if child.name in ("BuildManifest.json", "portable-evidence.json", "forgelab_display.bin"):
                    shutil.copyfile(child, dest / child.name)
            before = package_preview(dest)
            path = dest / "forgelab_display.bin"
            stamp = path.stat()
            raw = path.read_bytes()
            path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
            os.utime(path, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
            after = package_preview(dest)
            self.assertNotEqual(before.snapshot, after.snapshot)
            self.assertEqual(after.result["file_check"], "MISMATCH")
            self.assertEqual(after.result["build_evidence_check"], "PORTABLE_CONSISTENT")

    def test_unavailable_manifest(self):
        self.assertIn("error", package_preview(REPO / "docs").result)

    def test_invalid_manifest(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as folder:
            path = Path(folder)
            (path / "BuildManifest.json").write_text(json.dumps([]), encoding="utf-8")
            self.assertEqual(package_preview(path).result["file_check"], "UNKNOWN")

    def test_simulated_diagrams_never_look_real(self):
        a, b = [diagram_preview(REPO, rev) for rev in ("A", "B")]
        self.assertEqual([a["evidence_kind"], b["evidence_kind"]], ["simulated"] * 2)
        by_signal = [
            {row["signal"]: row["gpio"] for row in record["signals"]} for record in (a, b)
        ]
        self.assertIsNotNone(by_signal[0]["SDA"])
        self.assertIsNotNone(by_signal[0]["SCL"])
        self.assertNotEqual(by_signal[0]["SDA"], by_signal[1]["SDA"])
        self.assertEqual(by_signal[0]["SCL"], by_signal[1]["SCL"])
