"""F05 project scoping: each test uses harmless filename-only data under the repo."""
import json
from pathlib import Path, PurePosixPath
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from src.intake import checklist

ROOT = Path(__file__).resolve().parents[2]


class IntakeScopeTests(unittest.TestCase):
    def setUp(self):
        scratch_parent = Path(__file__).resolve().parent / ".scratch"
        scratch_parent.mkdir(exist_ok=True)
        self.base = Path(self.enterContext(tempfile.TemporaryDirectory(dir=scratch_parent)))
        self.root = self.base / "用户导入 资料"
        self.root.mkdir()

    def file(self, name, contents=b"synthetic; not a real project"):
        p = self.root / name
        p.parent.mkdir(exist_ok=True, parents=True)
        p.write_bytes(contents)
        return p

    def check_evidence(self, result):
        refs = [p for row in result["items"] for p in row["evidence"]]
        for p in [*refs, *result["projects"]]:
            self.assertFalse(PurePosixPath(p).is_absolute())
            self.assertNotIn("..", PurePosixPath(p).parts)
            self.assertNotIn(chr(92), p)
        self.assertNotIn(str(self.root), json.dumps(result, ensure_ascii=False))
        return refs

    def test_chinese_spaces_and_two_disjoint_projects(self):
        a = "方案 甲/主控 甲.eprj3"
        b = "方案 乙/主控 乙.eprj3"
        for path in [a, b, "方案 甲/BuildManifest.json", "方案 甲/甲版.bin",
                     "方案 乙/乙版.bin", "方案 乙/型号说明.md", "根目录无关固件.bin"]:
            self.file(path)
        r = checklist.scan(self.root)
        self.assertCountEqual(r["projects"], [a, b])
        self.assertTrue(r["requires_selection"])
        self.assertIsNone(r["selected_project"])
        self.assertEqual([i["title"] for i in r["items"]], ["工程选择"])
        self.assertFalse(any(p.endswith(".bin") for p in self.check_evidence(r)))

        chosen = checklist.scan(self.root, selected_project=a)
        self.assertCountEqual(chosen["projects"], [a, b])
        self.assertEqual(chosen["selected_project"], a)
        self.assertFalse(chosen["requires_selection"])
        refs = self.check_evidence(chosen)
        self.assertIn("方案 甲/甲版.bin", refs)
        self.assertIn("方案 甲/BuildManifest.json", refs)
        self.assertTrue(all(p.startswith("方案 甲/") for p in refs), refs)

    def test_ambiguous_sibling_entries_do_not_claim_shared_firmware(self):
        for path in ["Board/甲.eprj3", "Board/乙.eprj3",
                     "Board/同层固件.bin", "Board/BuildManifest.json"]:
            self.file(path)
        r = checklist.scan(self.root, selected_project="Board/甲.eprj3")
        self.assertFalse(r["requires_selection"])
        self.assertEqual(r["selected_project"], "Board/甲.eprj3")
        self.assertEqual(set(self.check_evidence(r)), {"Board/甲.eprj3"})

    def test_nested_competing_project_is_a_separate_scope(self):
        for path in ["甲/甲.eprj3", "甲/甲.bin",
                     "甲/可移植旧版/乙.eprj3", "甲/可移植旧版/乙.bin"]:
            self.file(path)
        r = checklist.scan(self.root, selected_project="甲/甲.eprj3")
        self.assertEqual(r["selected_project"], "甲/甲.eprj3")
        refs = self.check_evidence(r)
        self.assertIn("甲/甲.bin", refs)
        self.assertFalse(any("可移植旧版" in p for p in refs))

    def test_bare_bin_name_is_not_board_identity(self):
        name = "ESP32-S3_最终匹配_板版1.2.1.bin"
        self.file(name)
        self.file("不会运行.cmd", b"echo never_run > not_created.txt")
        r = checklist.scan(self.root)
        self.assertEqual(r["projects"], [])
        self.assertFalse(r["requires_selection"])
        self.assertIsNone(r["selected_project"])
        self.assertIn("不要靠固件名选包", r["next_action"])
        self.assertNotIn("ESP32-S3", r["next_action"])
        row = next(i for i in r["items"] if i["title"] == "固件候选")
        self.assertEqual(row["status"], "candidate")
        self.assertEqual(row["evidence"], [name])
        self.assertFalse((self.root / "not_created.txt").exists())
        self.check_evidence(r)

    def test_stale_absolute_or_outside_selection_does_not_open_path(self):
        self.file("甲/甲.eprj3")
        self.file("乙/乙.eprj3")
        outside = self.base / "外部工程.eprj3"
        outside.write_bytes(b"must not open a user-selected out-of-scope file")
        for path in ("甲/已删除.eprj3", "../外部工程.eprj3", str(outside)):
            with self.subTest(path=path):
                r = checklist.scan(self.root, selected_project=path)
                self.assertIsNone(r["selected_project"])
                self.assertTrue(r["requires_selection"])
                self.assertNotIn("外部工程.eprj3", self.check_evidence(r))

    def test_known_ignored_paths_and_mock_windows_reparse_do_not_add_choices(self):
        self.file("普通/甲.eprj3")
        self.file("普通/sch/一张图.esch2")
        self.file(".git/伪工程.eprj3")
        self.file("__pycache__/缓存.eprj3")
        blocked = self.file("联接点/假工程.eprj3").parent
        # Use a real directory with mocked Windows reparse metadata so this
        # test needs no administrator/developer mode to verify omission.
        stat_method = type(self.root).lstat
        def read_stat(path):
            s = stat_method(path)
            if path == blocked:
                return SimpleNamespace(st_mode=s.st_mode, st_dev=s.st_dev,
                                       st_file_attributes=checklist.REPARSE)
            return s
        with patch.object(type(self.root), "lstat", read_stat):
            r = checklist.scan(self.root)
        self.assertEqual(r["projects"], ["普通/甲.eprj3"])
        self.assertFalse(r["requires_selection"])
        self.assertIsNone(r["selected_project"])
        self.assertTrue(any("链接" in w or "联接" in w for w in r["warnings"]))
        self.assertTrue(any("版本控制" in w for w in r["warnings"]))
        self.assertFalse(any("伪工程" in p or "假工程" in p or "缓存" in p
                             for p in self.check_evidence(r)))

    def test_stm32_profile_keeps_source_options_not_eda_choices(self):
        released = "桌宠代码/适配1.2.1版本电路板的代码/桌宠代码hex文件/Project.hex"
        for path in [released, "桌宠代码/普通版本/Project.uvprojx",
                     "桌宠代码/国产主控版本/Project.uvprojx",
                     "语音固件/CI-03T/ci.bin", "语音固件/SU-03T1/su.bin",
                     "物料清单/V1.2.1.pdf"]:
            self.file(path)
        r = checklist.scan(self.root)
        self.assertEqual(r["projects"], [])
        self.assertFalse(r["requires_selection"])
        self.assertIn("先确认要复刻的硬件版本", r["next_action"])
        rows = {i["title"]: i for i in r["items"]}
        self.assertEqual(rows["主控固件 · Project.hex"]["evidence"], [released])
        self.assertEqual(len(rows["主控源码 · Keil 工程"]["evidence"]), 2)
        self.check_evidence(r)
