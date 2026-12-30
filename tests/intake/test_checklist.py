import json
from pathlib import Path, PurePosixPath
import stat
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from intake import checklist


class InventoryTests(unittest.TestCase):
    def setUp(self):
        area = Path(__file__).resolve().parent / ".scratch"
        area.mkdir(exist_ok=True)
        tmp = tempfile.TemporaryDirectory(dir=area)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "资料"
        self.root.mkdir()

    def make(self, rel, contents=b"test-only"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(contents)

    def scan(self):
        result = checklist.scan(self.root)
        for item in result["items"]:
            for ref in item["evidence"]:
                self.assertFalse(PurePosixPath(ref).is_absolute())
                self.assertNotIn("..", PurePosixPath(ref).parts)
        self.assertNotIn(str(self.root), json.dumps(result, ensure_ascii=False))
        return result

    def test_generic_unknown_firmware_and_tool_not_used(self):
        self.make("unknown.hex")
        self.make("tool.cmd", b"echo never-run > marker.txt")
        r = self.scan()
        self.assertIn("不要靠固件名选包", r["next_action"])
        self.assertFalse((self.root / "marker.txt").exists())
        i = {x["title"]: x for x in r["items"]}
        self.assertEqual(i["固件候选"]["status"], "candidate")
        self.assertEqual(i["随包程序 / 驱动"]["status"], "attention")

    def test_profile_ignores_objects_and_tool_binaries(self):
        released = "桌宠代码/适配1.2.1版本电路板的代码/桌宠代码hex文件/Project.hex"
        self.make(released)
        self.make("桌宠代码/旧源码/Objects/Project.hex")
        self.make("桌宠代码/新源码/Project.uvprojx")
        self.make("语音固件/CI-03T/jx_firm/ci.ota")
        self.make("语音固件/CI-03T/jx_firm/ci.bin")
        self.make("语音固件/SU-03T1/jx_firm/su_release.bin")
        self.make("语音固件/SU-03T1/jx_firm/su_release_update.bin")
        self.make("烧录工具/SU-03T1/pack/example.bin")
        self.make("烧录工具/SU-03T1/pack/tool.exe")
        self.make("物料清单/V1.2.1.pdf")
        self.make("桌宠模型/小尺寸.STEP")
        r = self.scan()
        rows = {x["title"]: x for x in r["items"]}
        self.assertIn("先确认要复刻的硬件版本", r["next_action"])
        self.assertIn("没买板", r["next_action"])
        self.assertIn("已有板", r["next_action"])
        self.assertEqual(rows["主控固件 · Project.hex"]["evidence"], [released])
        self.assertIn("源码目录 HEX 1", rows["主控固件 · Project.hex"]["note"])
        self.assertEqual(rows["语音固件 · SU-03T1"]["evidence"], ["语音固件/SU-03T1/jx_firm/su_release.bin"])
        self.assertEqual(rows["语音固件 · SU-03T1 update"]["evidence"], ["语音固件/SU-03T1/jx_firm/su_release_update.bin"])
        self.assertEqual(rows["语音固件 · CI-03T OTA"]["evidence"], ["语音固件/CI-03T/jx_firm/ci.ota"])
        self.assertEqual(rows["本地原理图 / PCB 原工程"]["status"], "missing")
        self.assertEqual(rows["物料清单"]["status"], "found")
        self.assertEqual(rows["结构外壳"]["status"], "found")

    def test_folder_name_alone_not_recognized(self):
        self.make("【总资料】V1.2.1资料汇总/app.bin")
        self.assertTrue(any(x["title"] == "固件候选" for x in self.scan()["items"]))

    def test_capped_scan_does_not_claim_missing(self):
        self.make("a.txt")
        self.make("b.txt")
        with patch.object(checklist, "MAX_ENTRIES", 1):
            result = self.scan()
        self.assertTrue(any("读取上限" in w for w in result["warnings"]))
        self.assertFalse(any(x["status"] == "missing" for x in result["items"]))

    def test_depth_limit(self):
        self.make("a/b/c/my.bin")
        with patch.object(checklist, "MAX_DEPTH", 1):
            self.assertTrue(any("超过" in w for w in self.scan()["warnings"]))

    def test_root_file_is_not_a_directory(self):
        self.make("single.hex")
        result = checklist.scan(self.root / "single.hex")
        self.assertEqual(result["items"], [])

    def test_reparse_marker_rejected(self):
        meta = SimpleNamespace(st_mode=stat.S_IFDIR, st_file_attributes=checklist.REPARSE)
        self.assertTrue(checklist._linked(meta))

    @unittest.skipUnless(sys.platform == "win32", "Windows directory junction")
    def test_junction_and_direct_root_are_not_followed(self):
        # Real NTFS reparse point, including on accounts without symlink rights.
        import _winapi
        outer = self.root.parent / "模拟工程外"
        outer.mkdir()
        sentinel = outer / "外部固件.bin"
        sentinel.write_bytes(b"fixture")
        link = self.root / "目录联接"
        try:
            _winapi.CreateJunction(str(outer), str(link))
        except PermissionError as exc:
            if exc.winerror != 5:
                raise
            self.skipTest("Windows sandbox denies directory junctions")
        self.addCleanup(link.rmdir)
        self.assertTrue(link.is_dir())
        result = self.scan()
        self.assertTrue(any("链接" in w for w in result["warnings"]))
        self.assertEqual(checklist._enumerate(self.root)[0], [])
        self.assertFalse(any(item["evidence"] for item in result["items"]))
        self.assertEqual(checklist.scan(link)["items"], [])
        self.assertEqual(sentinel.read_bytes(), b"fixture")

    def test_link_not_followed_if_filesystem_supports_it(self):
        outer = self.root.parent / "外"
        outer.mkdir()
        (outer / "外部固件.bin").write_bytes(b"external path must not appear")
        try:
            (self.root / "outside").symlink_to(outer, target_is_directory=True)
        except OSError as e:
            self.skipTest(f"symlink unavailable on this Windows account: {e.winerror if hasattr(e, 'winerror') else e.errno}")
        result = self.scan()
        self.assertTrue(any("链接" in w for w in result["warnings"]))
        self.assertFalse(any("外部固件" in ref for x in result["items"] for ref in x["evidence"]))
        self.assertEqual(checklist.scan(self.root / "outside")["items"], [])

    def test_generic_release_materials_are_candidates(self):
        self.make("app.bin")
        self.make("board.eprj3")
        self.make("BuildManifest.json")
        result = self.scan()
        self.assertIn("手动选定", result["next_action"])
        rows = {x["title"]: x for x in result["items"]}
        self.assertEqual(rows["原理图 / PCB 原工程"]["status"], "candidate")
        self.assertEqual(rows["发布与构建记录"]["status"], "candidate")


if __name__ == "__main__":
    unittest.main()
