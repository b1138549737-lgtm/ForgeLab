"""F06 metadata-only environment tests; these never run a tool or installer."""
from pathlib import Path
import os
import subprocess
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from src.environment import diagnostics as d

ROOT = Path(__file__).resolve().parents[2]


class MetadataEnvironmentTests(unittest.TestCase):
    def setUp(self):
        scratch = Path(__file__).resolve().parent / ".scratch"
        scratch.mkdir(exist_ok=True)
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory(dir=scratch))).resolve()
        self.sdk = self.root / "工具环境 中文 SDK"
        self.build_sdk(self.sdk)
        self.no_path = {"PATH": "", "IDF_PATH": ""}
        # Assertions at process boundaries catch even a mistaken attempt to
        # execute a bundled script or probe an executable with --version.
        for owner, attr in [(subprocess, "run"), (subprocess, "check_output"),
                            (subprocess, "Popen"), (os, "system")]:
            self.enterContext(patch.object(owner, attr, side_effect=AssertionError(attr)))

    @staticmethod
    def build_sdk(path):
        cmake = path / "tools" / "cmake"
        cmake.mkdir(parents=True)
        (path / "tools" / "idf.py").write_text(
            'raise RuntimeError("fixture marker, not executable")\n', encoding="utf-8")
        (cmake / "project.cmake").write_text("# fixture marker\n", encoding="utf-8")
        (cmake / "version.cmake").write_text(
            "set(IDF_VERSION_MAJOR 6)\nset(IDF_VERSION_MINOR 0)\nset(IDF_VERSION_PATCH 1)\n",
            encoding="utf-8")

    def inspect(self, **kwargs):
        result = d.inspect_environment(**kwargs)
        return result, {x["id"]:x for x in result["tools"]}

    def test_package_path_has_zero_file_or_directory_probes(self):
        with (patch.object(Path, "stat", side_effect=AssertionError("stat")),
              patch.object(Path, "lstat", side_effect=AssertionError("lstat"))):
            r, records = self.inspect(intent="package", profile="esp-idf",
                                      manual={"esp-idf": str(self.sdk)}, environ=self.no_path)
        self.assertEqual(r["intent"], "package")
        self.assertTrue(records)
        self.assertEqual({m["status"] for m in records.values()}, {"NOT_REQUIRED"})
        self.assertTrue(all(not row["path"] for row in records.values()))

    def test_manual_sdk_not_on_path_recovers_to_metadata_ready(self):
        _, missing = self.inspect(intent="rebuild", environ=self.no_path)
        self.assertEqual(missing["esp-idf"]["status"], "NOT_FOUND")
        before = self.sdk.joinpath("tools/idf.py").read_bytes()
        _, located = self.inspect(intent="rebuild", manual={"esp-idf": str(self.sdk)},
                                  environ=self.no_path)
        sdk = located["esp-idf"]
        self.assertEqual(sdk["status"], "READY")
        self.assertEqual(sdk["version"], "6.0.1")
        self.assertEqual(Path(sdk["path"]), self.sdk)
        self.assertTrue(sdk["official_url"].startswith("https://"))
        self.assertEqual(self.sdk.joinpath("tools/idf.py").read_bytes(), before)
        self.assertEqual(self.no_path, {"PATH": "", "IDF_PATH": ""})

    def test_missing_explicit_path_can_be_corrected(self):
        _, invalid = self.inspect(intent="rebuild",
                                  manual={"esp-idf": str(self.root / "missing")},
                                  environ=self.no_path)
        self.assertEqual(invalid["esp-idf"]["status"], "INVALID_PATH")
        _, retry = self.inspect(intent="rebuild", manual={"esp-idf": str(self.sdk)},
                                environ=self.no_path)
        self.assertEqual(retry["esp-idf"]["status"], "READY")

    def test_candidate_executable_path_not_build_ready(self):
        path_tools = self.root / "路径中的工具"
        path_tools.mkdir()
        name = "cmake.exe" if os.name=="nt" else "cmake"
        exe = path_tools / name
        exe.write_bytes(b"not a real executable")
        _, located = self.inspect(intent="rebuild", environ={"PATH": str(path_tools), "IDF_PATH": ""})
        self.assertEqual(located["cmake"]["status"], "FOUND_UNVERIFIED")
        self.assertEqual(Path(located["cmake"]["path"]), exe)
        _, absent = self.inspect(intent="rebuild", environ=self.no_path)
        self.assertEqual(absent["cmake"]["status"], "NOT_FOUND")

    def test_unsafe_inputs_rejected_before_probe(self):
        paths = [str(self.root / ".." / self.root.name / self.sdk.name), "relative-idf",
                 r"\\localhost\imaginary_share\idf"]
        seen = []
        method = type(self.root).lstat
        def guarded(path, *args, **kwargs):
            seen.append(str(path))
            if str(path) in paths:
                raise AssertionError("unsafe input probed")
            return method(path, *args, **kwargs)
        for candidate in paths:
            with self.subTest(candidate=candidate), patch.object(type(self.root), "lstat", guarded):
                _, result = self.inspect(intent="rebuild", manual={"esp-idf": candidate},
                                         environ=self.no_path)
                self.assertEqual(result["esp-idf"]["status"], "INVALID_PATH")
        self.assertFalse(set(paths) & set(seen))

    def test_mock_reparse_sdk_refused_without_looking_inside(self):
        method = type(self.root).lstat
        def stat_fn(path, *args, **kwargs):
            if path == self.sdk:
                original = method(path, *args, **kwargs)
                return SimpleNamespace(st_mode=original.st_mode, st_file_attributes=0x400)
            if self.sdk in path.parents:
                raise AssertionError("followed into a reparse point")
            return method(path, *args, **kwargs)
        with patch.object(type(self.root), "lstat", stat_fn):
            _, result = self.inspect(intent="rebuild", manual={"esp-idf": str(self.sdk)},
                                     environ=self.no_path)
        self.assertEqual(result["esp-idf"]["status"], "INVALID_PATH")

    def test_keil_profile_does_not_send_user_to_esp_idf(self):
        _, result = self.inspect(intent="rebuild", profile="keil", environ=self.no_path)
        self.assertEqual(set(result), {"keil"})
        self.assertEqual(result["keil"]["status"], "NOT_FOUND")

    def test_metadata_deadline_does_not_wait_for_stalled_inspection(self):
        started, release, finished = (threading.Event() for i in range(3))
        def slow(*args, **kwargs):
            started.set()
            try:
                if not release.wait(2):
                    raise RuntimeError("test failed to release worker")
                return d._row(args[0], "FOUND_UNVERIFIED")
            finally:
                finished.set()
        with patch.object(d, "_probe_tool", slow):
            try:
                _, records = self.inspect(intent="rebuild", environ=self.no_path, timeout_s=.05)
                self.assertTrue(started.wait(.5))
                self.assertFalse(finished.is_set(), "caller has waited for stalled metadata")
                self.assertTrue(any(row["status"] == "TIMEOUT" for row in records.values()))
                self.assertFalse(any(row["status"] == "READY" for row in records.values()))
                _, next_try = self.inspect(intent="rebuild", environ=self.no_path, timeout_s=.05)
                self.assertEqual({row["status"] for row in next_try.values()}, {"TIMEOUT"})
            finally:
                release.set()
                self.assertTrue(finished.wait(1))
                self.assertTrue(d.WORKER.acquire(timeout=1), "worker cleanup left the lock held")
                d.WORKER.release()
    def test_selected_import_tree_cannot_supply_manual_tools(self):
        _, result = self.inspect(intent="rebuild", manual={"esp-idf": str(self.sdk)},
                                 environ=self.no_path, untrusted_roots=(self.sdk.parent,))
        self.assertEqual(result["esp-idf"]["status"], "INVALID_PATH")
    def test_unsupported_intent_or_profile_never_probes(self):
        with patch.object(d, "_probe_tool", side_effect=AssertionError("must not probe")):
            for selection in [{"intent": "compile"}, {"intent": "rebuild", "profile": "wrong"}]:
                _, rows = self.inspect(**selection, environ=self.no_path)
                self.assertEqual(rows, {})