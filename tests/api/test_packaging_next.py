import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from src.api import launcher
from src.api.bridge import ForgeLabApi, ROOT
from tools.next_pkg.verify_bundle import check_names


class PackagingNext(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.db = self.folder / "测试.db"

    def test_source_config(self):
        with patch.object(sys, "frozen", False, create=True):
            result = ForgeLabApi(self.db).get_mcp_snippet()
        self.assertEqual(result["command"], sys.executable)
        self.assertEqual(result["args"][:-1], ["-I", "-B", "-X", "utf8", "-c"])
        self.assertIn(repr(str(ROOT)), result["args"][-1])

    def test_frozen_config(self):
        exe = self.folder / "ForgeLab-MCP.exe"
        exe.touch()
        with patch.object(sys, "frozen", True, create=True), \
                patch.object(sys, "executable", str(self.folder / "ForgeLab-Next.exe")):
            result = ForgeLabApi(self.db).get_mcp_snippet()
        config = json.loads(result["config_json"])["mcpServers"]["forgelab"]
        self.assertEqual(config, dict(command=str(exe.resolve()), args=[]))

    def test_windowed_smoke_file(self):
        report = self.folder / "nested" / "结果.json"
        args = ["--db", str(self.db), "--smoke-file", str(report)]
        with patch.object(sys, "stdout", None):
            self.assertEqual(launcher.main(args), 0)
        data = json.loads(report.read_text(encoding="utf8"))
        self.assertTrue(data["health"]["ok"])
        self.assertEqual(data["project_count"], 0)
        self.assertEqual(data["frontend_ready"], (ROOT / "frontend/dist/index.html").is_file())
        self.assertEqual(data["mcp_exe_ready"], Path(sys.executable).with_name("ForgeLab-MCP.exe").is_file())
        report.write_bytes(b"previous")
        with patch.object(Path, "replace", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                launcher.main(args)
        self.assertEqual(report.read_bytes(), b"previous")
        self.assertEqual(list(report.parent.iterdir()), [report])

    def test_zip_hygiene(self):
        check_names(["ForgeLab-Next.exe", "_internal/frontend/dist/index.html", "ThirdParty/LICENSE.txt"])
        for name in ("x.db", "A.DAT", "x.sqlite-wal", "docs/HANDOVER.md", "_local_imports/a",
                     ".env", ".agents/x", r"folder\.git\config", "../foo", "dist/Workspace/x"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                check_names([name])
