"""Synthetic publisher/packaging tests. No compiler, serial port or network used."""
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/package"))
import manifest
import build_release


class PackageTests(unittest.TestCase):
    def setUp(self):
        scratch = ROOT / "tests/package/.scratch"
        scratch.mkdir(exist_ok=True)
        self.tmp = tempfile.TemporaryDirectory(dir=scratch)
        self.addCleanup(self.tmp.cleanup)
        base = Path(self.tmp.name)
        run = self.run_dir = base / "A-001122334455"
        self.dest = base / "release"
        self.source = source = run / "source"
        self.build_dir = build = run / "build"
        for folder in (source / "main", source / "variants", build / "config"):
            folder.mkdir(parents=True)
        files = {}
        for name in build_release.INPUTS + ("variants/A.defaults",):
            data = (ROOT / "examples/firmware" / name).read_bytes()
            (source / name).write_bytes(data)
            files[name] = manifest.sha(data)
        manifest.write(run / "source_snapshot.json", files)
        self.status = dict(evidence_kind="simulated", exit_codes=[0, 0], target="esp32s3",
                           build_id=run.name, board_rev="A")
        manifest.write(run / "status.json", self.status)
        (run / "build.log").write_text("simulated; no IDF executed")
        (run / "sdkconfig").write_text("test-only")
        self.desc = dict(project_name="forgelab_display", target="esp32s3", app_bin="forgelab_display.bin",
                         project_path=str(source), build_dir=str(build), config_file=str(run / "sdkconfig"),
                         git_revision="test-only")
        manifest.write(build / "project_description.json", self.desc)
        manifest.write(build / "compile_commands.json", [dict(file=str(source / "main/display.c"))])
        (build / "config/sdkconfig.h").write_text("#define CONFIG_FORGELAB_SDA 8\n#define CONFIG_FORGELAB_SCL 9\n")
        (build / self.desc["app_bin"]).write_bytes(b"synthetic bytes FL-I2C-v1:SDA=8;SCL=9;END")

    def issue(self):
        return manifest.publish(self.run_dir, self.dest)

    def test_portable_offline(self):
        out = self.issue()
        self.assertEqual(len(list(out.iterdir())), 3)
        result = manifest.inspect(out)
        self.assertEqual((result["file_check"], result["build_evidence_check"], result["evidence_kind"]),
                         ("MATCH", "PORTABLE_CONSISTENT", "simulated"))

    def test_manifest_cannot_relabel_application(self):
        out = self.issue()
        app = out / self.desc["app_bin"]
        replacement = b"other binary of a different size"
        app.write_bytes(replacement)
        m = manifest.parse(out / "BuildManifest.json")
        m["artifact"].update(sha256=manifest.sha(replacement), size_bytes=len(replacement))
        manifest.write(out / "BuildManifest.json", m)
        result = manifest.inspect(out)
        self.assertEqual((result["file_check"], result["build_evidence_check"]), ("MATCH", "UNKNOWN"))
        self.assertIn("build output", result["evidence_reason"])

    def test_real_claim_requires_consistent_compiled_marker_on_selected_bytes(self):
        out = self.issue()
        p = out / "portable-evidence.json"
        e = manifest.parse(p)
        m = manifest.parse(out / "BuildManifest.json")
        m["evidence_kind"] = e["evidence_kind"] = "real"
        for payload in (b"without marker", b"FL-I2C-v1:SDA=8;SCL=9;END\0FL-I2C-v1:SDA=10;SCL=9;END"):
            e["app_output_record"].update(artifact_sha256=manifest.sha(payload), size_bytes=len(payload))
            m["artifact"].update(sha256=manifest.sha(payload), size_bytes=len(payload))
            (out / "forgelab_display.bin").write_bytes(payload)
            manifest.write(p, e)
            m["portable_sha256"] = manifest.sha(p.read_bytes())
            manifest.write(out / "BuildManifest.json", m)
            result = manifest.inspect(out)
            self.assertEqual((result["file_check"], result["build_evidence_check"]), ("MATCH", "UNKNOWN"))
            self.assertIn("compiled marker", result["evidence_reason"])

    def test_same_name_same_length_substitution(self):
        out = self.issue()
        p = out / self.desc["app_bin"]
        before = manifest.inspect(out)
        p.write_bytes(b"X" * p.stat().st_size)
        after = manifest.inspect(out)
        self.assertNotEqual(before["actual_sha256"], after["actual_sha256"])
        self.assertEqual((after["file_check"], after["build_evidence_check"]),
                         ("MISMATCH", "PORTABLE_CONSISTENT"))

    def test_build_evidence_missing_but_bytes_match(self):
        out = self.issue()
        (out / "portable-evidence.json").unlink()
        result = manifest.inspect(out)
        self.assertEqual((result["file_check"], result["build_evidence_check"]), ("MATCH", "UNKNOWN"))

    def test_bad_size_preserves_correct_digest(self):
        out = self.issue()
        m = manifest.parse(out / "BuildManifest.json")
        m["artifact"]["size_bytes"] += 1
        manifest.write(out / "BuildManifest.json", m)
        result = manifest.inspect(out)
        self.assertEqual((result["file_check"], result["file_size_check"],
                          result["build_evidence_check"]), ("MATCH", "MISMATCH", "UNKNOWN"))

    def test_mixed_evidence(self):
        out = self.issue()
        m = manifest.parse(out / "BuildManifest.json")
        m["evidence_kind"] = "real"
        manifest.write(out / "BuildManifest.json", m)
        result = manifest.inspect(out)
        self.assertEqual((result["file_check"], result["build_evidence_check"], result["evidence_kind"]),
                         ("MATCH", "UNKNOWN", "mixed"))

    def test_failed_compile_rejects_historical_bin(self):
        self.status["exit_codes"] = [0, 1]  # Even though a named BIN still exists in this directory.
        manifest.write(self.run_dir / "status.json", self.status)
        with self.assertRaisesRegex(ValueError, "failed"):
            self.issue()
        self.assertFalse(self.dest.exists())

    def test_changed_driver_even_with_fresh_snapshot(self):
        p = self.source / "main/display.c"
        p.write_bytes(p.read_bytes().replace(b".sda_io_num = CONFIG_FORGELAB_SDA",
                                              b".sda_io_num = GPIO_NUM_15"))
        hashes = manifest.parse(self.run_dir / "source_snapshot.json")
        hashes["main/display.c"] = manifest.sha(p.read_bytes())
        manifest.write(self.run_dir / "source_snapshot.json", hashes)
        with self.assertRaisesRegex(ValueError, "unreviewed driver binding"):
            self.issue()

    def test_wrong_target_or_run(self):
        self.desc["build_dir"] = str(self.build_dir.parent)
        manifest.write(self.build_dir / "project_description.json", self.desc)
        with self.assertRaisesRegex(ValueError, "another run"):
            self.issue()

    def test_compiled_marker_required(self):
        (self.build_dir / self.desc["app_bin"]).write_bytes(b"other-build")
        with self.assertRaisesRegex(ValueError, "marker missing"):
            self.issue()

    def test_edited_source_rejected(self):
        (self.source / "main/display.c").write_text("other source")
        with self.assertRaisesRegex(ValueError, "snapshot changed"):
            self.issue()

    def test_package_reference_must_not_escape_root(self):
        out = self.issue()
        m = manifest.parse(out / "BuildManifest.json")
        m["artifact"]["relative_path"] = "../outside.bin"
        manifest.write(out / "BuildManifest.json", m)
        self.assertEqual(manifest.inspect(out)["file_check"], "UNKNOWN")

    def test_no_overwrite(self):
        out = self.issue()
        with self.assertRaisesRegex(ValueError, "exists"):
            self.issue()
        self.assertEqual(manifest.inspect(out)["file_check"], "MATCH")

    def test_failed_command_does_not_publish(self):
        with tempfile.TemporaryDirectory(dir=self.tmp.name) as tmp:
            # Use copied, owned example; never execute an SDK or package an older run.
            local = Path(tmp)
            import shutil
            for name in build_release.INPUTS + ("variants/A.defaults",):
                p = local / name
                p.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / "examples/firmware" / name, p)
            (local / "tools").mkdir()
            (local / "tools/idf.py").write_text("# mock")
            with patch.object(build_release, "EXAMPLE", local), patch.dict("os.environ", IDF_PATH=str(local)), \
                 patch("build_release.subprocess.run") as runner:
                runner.return_value.returncode = 5
                with self.assertRaisesRegex(RuntimeError, "no release"):
                    build_release.build("A")
                self.assertEqual(runner.call_count, 1)
            self.assertFalse((local / "releases").exists())


if __name__ == "__main__":
    unittest.main()
