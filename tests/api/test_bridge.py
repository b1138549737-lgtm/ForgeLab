import base64
import csv
import io
import socket
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from src.api.bridge import ForgeLabApi, ROOT
from src.eda import coach66, interactive, live, multiple
from src.ui.project_space import Projects, encode


class BridgeTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "projects.db"
        self.api = ForgeLabApi(self.path)

    def snapshot(self, name="副板"):
        return dict(name=name, border="M0 0L10 0L10 10Z", layers={"1": [[0.2, "M1 1L2 2"]]},
                    points=[dict(ref="FPC1", side="T", x=1, y=2, bom="排线座",
                                 pads=[["1", 1, 1.5, 2, "RECT", 0.3, 1.2, 0, None]]),
                            dict(ref="R2", side="B", x=3, y=4,
                                 pads=[["2", 12, 3, 4, "ROUND", 1, 1, 90, ["ROUND", 0.4]]])],
                    lines=[dict(refs=["FPC1"], qty=1, model="连接器", pkg="SMD", code="C123")])

    def save_project(self, evidence=None):
        state = dict(id=1, busy=False, title="控制板", url="https://example.org/pcb",
                     cover="file:///private.jpg", hasBoard=True,
                     author101={"intro": "这是一块控制板。"},
                     groups=[[dict(text=f"第{i}项待核") for i in range(8)]])
        lib = SimpleNamespace(board_index=[dict(tag="B1", name="主板")],
                              board_rows={"B1": [["电阻", "", "10K", "0603", "C1", "1",
                                                  f"R{i}", "工程导出"] for i in range(125)]},
                              downloads84=[["说明.zip", "https://image.lceda.cn/attachments/a.zip"]],
                              fw_blobs={"a.bin": b"private"})
        bridge = SimpleNamespace(state=state, _snapshot=(None, lib))
        ev = evidence or dict(tag87="B2", board66="副板", view59={"pads": {"U1": [[1], [2]]}},
                  groups61=[dict(label="芯片", refs=["U1"], qty=1, valid=True)])
        ui = dict(pos=1, verified=1, stage=0, seq=2, notes=[], done=[],
                  cart={"material46": {"evidence": ev}})
        return Projects(self.path).save(bridge, 1, None, ui)

    def execute(self, sql, *args):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute(sql, args)

    def test_missing_and_empty_database(self):
        with patch.dict(os.environ, FORGELAB_NEXT_DB=str(self.path)):
            api = ForgeLabApi()
        self.assertEqual(api.health()["db_path"], str(self.path))
        for exists in (False, True):
            if exists:
                self.path.touch()
            health = api.health()
            self.assertTrue(health["ok"])
            self.assertEqual(health["project_count"], 0)
            self.assertEqual(health["version"], (ROOT / "VERSION").read_text().strip())
            self.assertEqual(api.list_projects(), dict(ok=True, db_path=str(self.path), items=[]))
            self.assertEqual(self.path.exists(), exists)

    def test_config_whitelist_and_atomic_save(self):
        defaults = dict(theme="light", dev_prompt_preview=False, ai_privacy_mode="summary_only", onboarding_done=False)
        self.assertEqual(self.api.get_app_config()["config"], defaults)
        for invalid in ([], {"unknown": 1}, {"theme": "auto"}, {"dev_prompt_preview": 1},
                        {"ai_privacy_mode": "full", "theme": "dark"}):
            self.assertFalse(self.api.save_app_config(invalid)["ok"])
        self.assertFalse(self.path.with_name("next_ui_config.json").exists())
        self.api.save_app_config({"theme": "dark"})
        with patch("src.api.bridge.os.replace", side_effect=OSError):
            self.assertFalse(self.api.save_app_config({"theme": "light"})["ok"])
        self.assertEqual(ForgeLabApi(self.path).get_app_config()["config"], dict(defaults, theme="dark"))

    def test_encrypted_details_and_listing_do_not_write(self):
        key = self.save_project()
        before = self.path.read_bytes()
        item, = self.api.list_projects()["items"]
        self.assertEqual((item["status_badge"], item["status_tone"], item["cover"]), ("已对齐 EDA", "ok", ""))
        detail = self.api.open_project(key)["project"]
        self.assertEqual(detail["overview_summary"], "这是一块控制板。")
        self.assertEqual(detail["read_only_warning"], "")
        self.assertEqual(len(detail["risk_highlights"]), 5)
        self.assertEqual(len(detail["bom_preview"]), 120)
        self.assertEqual(detail["bom_preview"][0]["refs"], ["R0"])
        self.assertEqual(detail["stats"], dict(board_count=2, bom_group_count=126,
                                               pad_count=2, source_count=5))
        self.assertNotIn("private", json.dumps(detail, allow_nan=False))
        self.assertEqual(self.path.read_bytes(), before)

    def test_saved_geometry(self):
        ev = coach66.snapshot66(self.snapshot())
        ev["tag87"] = "B2"
        ev["view59"]["pads"]["FPC1"][0].pop()
        project = self.api.open_project(self.save_project(ev))["project"]
        json.dumps(project, allow_nan=False)
        self.assertEqual(list(project["board_geometries"]), ["B2"])
        geo = project["board_geometries"]["B2"]
        self.assertEqual(geo["pads"]["FPC1"], [dict(pin="1", layer=1, x=1.5, y=2,
                                                   kind="RECT", w=0.3, h=1.2, angle=0, hole=None)])
        self.assertEqual(geo["pads"]["R2"][0]["hole"], ["ROUND", 0.4])
        self.assertEqual([c["side"] for c in geo["components"]], ["T", "B"])
        self.assertEqual(geo["components"][0]["label"], "排线座")

    @patch.object(live, "sessions")
    def test_highlight_invalid(self, sessions):
        for ref in ("", " FPC1", "U1\n", "a" * 41, "R1;alert(1)", None, "-U"):
            self.assertEqual(self.api.eda_highlight_ref(ref), dict(ok=False, error="位号格式无效。"))
        sessions.assert_not_called()
        sessions.return_value = []
        self.assertIn("未检测到", self.api.eda_highlight_ref("U1")["error"])

    @patch.object(live, "sessions", return_value=[dict(id="1"), dict(id="2")])
    @patch.object(live, "identify")
    @patch.object(live, "invoke")
    def test_highlight_match(self, invoke, identify, sessions):
        identify.side_effect = [dict(board="副板"), dict(board="主板", tab="T", project="P", uuid="B")]
        invoke.return_value = dict(found=True, matched=2)
        result = self.api.eda_highlight_ref("fpc1", "主板")
        self.assertEqual(result, dict(ok=True, board="主板", matched=2, ref="fpc1",
                                      message="已在嘉立创 EDA「主板」中定位 fpc1"))
        invoke.assert_called_once()
        sid, script = invoke.call_args.args
        self.assertEqual(sid, "2")
        for expected in ("getState_Designator", "doSelectPrimitives", "zoomToSelectedPrimitives", "PCB_CHANGED"):
            self.assertIn(expected, script)
        self.assertNotIn("openDocument", script)

    @patch.object(live, "sessions", return_value=[dict(id="1")])
    @patch.object(live, "identify", return_value=dict(board="副板"))
    @patch.object(live, "invoke")
    def test_highlight_board_mismatch(self, invoke, identify, sessions):
        result = self.api.eda_highlight_ref("U1", "主板")
        self.assertFalse(result["ok"])
        self.assertIn("请切到「主板」", result["error"])
        invoke.assert_not_called()

    @patch.object(live, "sessions", return_value=[dict(id="1")])
    @patch.object(live, "identify", return_value=dict(board="主板"))
    @patch.object(live, "invoke", return_value=dict(found=False))
    def test_highlight_missing(self, invoke, identify, sessions):
        result = self.api.eda_highlight_ref("R9")
        self.assertEqual(result, dict(ok=False, error="当前 PCB「主板」中未找到位号 R9。"))
        invoke.side_effect = ValueError("PCB_CHANGED")
        self.assertFalse(self.api.eda_highlight_ref("R9")["ok"])

    @patch.object(live, "sessions")
    def test_eda_scan(self, sessions):
        sessions.side_effect = [[dict(id=3, title="专业版", project=None)], [], OSError()]
        self.assertEqual(self.api.eda_scan(), dict(ok=True, items=[
            dict(id="3", title="专业版", project="", board="")]))
        for _ in range(2):
            result = self.api.eda_scan()
            self.assertFalse(result["ok"])
            self.assertEqual(result["items"], [])
            self.assertIn("PATH", result["error"])

    @patch.object(live, "sessions", return_value=[dict(id="sid")])
    @patch.object(live, "identify")
    @patch.object(live, "capture")
    @patch.object(interactive, "native", return_value={"files": {}})
    @patch.object(interactive, "capture_pads", return_value=[])
    @patch.object(interactive, "convert")
    def test_eda_import_active(self, convert, pads, native, capture, identify, sessions):
        self.save_project()
        before = self.path.read_bytes()
        target = dict(title="控制器", board="副板", project="p", uuid="b")
        identify.return_value = target
        files = dict(bom=b"Designator\tComment\nFPC1\tFPC",
                     positions=b"Designator\tX\tY\tLayer\nFPC1\t1\t2\tT")
        capture.return_value = ({k: live.table(v) for k, v in files.items()}, files)
        model = self.snapshot()
        model["layers"] = {1: model["layers"]["1"]}
        convert.return_value = model
        detail = self.api.eda_import_active("sid", mode="active")["project"]
        self.assertTrue(detail["key"].startswith("next:"))
        self.assertEqual(detail["title"], "控制器")
        self.assertEqual(convert.call_args.args[3][0]["bom"], "FPC")
        self.assertEqual(detail["stats"], dict(board_count=1, pad_count=2,
                                               bom_group_count=1, source_count=1))
        self.assertEqual(detail["bom_preview"][0]["lcsc"], "C123")
        self.assertEqual(detail["sources"][0]["title"], "副板")
        geo = detail["board_geometries"][detail["boards"][0]["id"]]
        self.assertEqual(geo["layers"], self.snapshot()["layers"])
        self.assertNotIn("快照", geo["warning"])
        tree = dict(project="p", title="控制器", items=[dict(uuid="b", name="副板")])
        with patch.object(live, "invoke", return_value=tree), patch.object(multiple, "capture_one") as multi:
            result = self.api.eda_import_active("sid", target_project_key=detail["key"])
            self.assertTrue(result["saved"])
            self.assertEqual(result["project"]["boards"], detail["boards"])
            multi.assert_not_called()
        identify.side_effect = [target, dict(board="另一块")]
        self.assertFalse(self.api.eda_import_active("sid", mode="active")["ok"])
        self.assertEqual(before, self.path.read_bytes())

    @patch.object(live, "sessions", return_value=[dict(id="sid")])
    @patch.object(live, "identify", side_effect=ValueError)
    @patch.object(live, "single_board", return_value=dict(board="副板"))
    def test_missing_active_board(self, single, identify, sessions):
        for sid in ("", " ", "old"):
            self.assertFalse(self.api.eda_import_active(sid, mode="active")["ok"])
        identify.assert_not_called()
        self.assertIn("PCB", self.api.eda_import_active("sid", mode="active")["error"])
        single.assert_called_once_with("sid")

    def test_local_board(self):
        path = self.path.with_name("board.json")
        for data, count in [(self.snapshot(), 1), ([self.snapshot(), self.snapshot("主板")], 2)]:
            path.write_text(json.dumps(data), encoding="utf-8-sig")
            detail = self.api.import_local_board(str(path))["project"]
            self.assertEqual(detail["stats"]["board_count"], count)
            self.assertEqual(len(detail["board_geometries"]), count)
            self.assertEqual(detail["bom_preview"][0]["lcsc"], "C123")
            self.assertEqual(len(detail["sources"]), count)
            json.dumps(detail, allow_nan=False)
        win = Mock()
        self.api._set_window(win)
        win.create_file_dialog.side_effect = [None, (str(path),)]
        with patch.dict(sys.modules, webview=Mock()):
            self.assertEqual(self.api.import_local_board(), dict(ok=True, cancelled=True))
            self.assertTrue(self.api.import_local_board()["ok"])
        for body in ("invalid", "{}", "[]", " " * 3_000_001):
            path.write_text(body, encoding="utf8")
            self.assertFalse(self.api.import_local_board(str(path))["ok"])
        self.assertFalse(self.path.exists())

    @patch("webbrowser.open", return_value=True)
    @patch("src.api.bridge.build_opener")
    def test_catalog(self, opener, browse):
        from PIL import Image
        for code in (None, "C0", "c123", "C12３", "C123\n", "C12345678901", "https://example.org"):
            for method in (self.api.get_part_photo, self.api.open_part_link):
                self.assertEqual(method(code)["status"], "invalid")
        opener.assert_not_called()
        browse.assert_not_called()
        link = "https://so.szlcsc.com/global.html?k=C123"
        self.assertEqual(self.api.open_part_link("C123"), dict(ok=True, url=link))
        browse.assert_called_once_with(link)
        png = io.BytesIO()
        Image.new("RGB", (720, 360)).save(png, "PNG")
        front = "https://assets.lcsc.com/C123_front.jpg"
        data = dict(productModel="FPC", brandNameCn="连接", encapStandard="SMD",
                    pdfUrl="https://example.org/a.pdf", productImages=[
                        "https://assets.lcsc.com.evil.org/_front", "https://assets.lcsc.com/back", front])
        fetch = opener.return_value.open
        fetch.side_effect = [io.BytesIO(json.dumps(dict(result=data)).encode()), io.BytesIO(png.getvalue())]
        with patch.dict(os.environ, LOCALAPPDATA=str(self.path.parent)):
            item = self.api.get_part_photo("C123", "私有标签")
            self.assertTrue(item["ok"])
            self.assertEqual(self.api.get_part_photo("C123"), item)
            self.assertEqual(fetch.call_count, 2)
            detail, image = fetch.call_args_list
            self.assertEqual(detail.args[0].full_url,
                             "https://wmsc.lcsc.com/ftps/wm/product/detail?productCode=C123")
            self.assertEqual(detail.args[0].get_header("Accept"), "application/json")
            self.assertEqual(image.args[0].full_url, front)
            for call in (detail, image):
                self.assertEqual(call.kwargs["timeout"], 12)
                self.assertIn("Mozilla/5.0", call.args[0].get_header("User-agent"))
            path = self.path.parent / "ForgeLab/catalog93/C123.json"
            old = json.loads(path.read_text("utf8"))
            del old["brand"], old["datasheet_url"]
            path.write_text(json.dumps(old), encoding="utf8")
            fetch.side_effect = [io.BytesIO(json.dumps(dict(result=data)).encode()), io.BytesIO(png.getvalue())]
            self.assertEqual(self.api.get_part_photo("C123"), item)
            self.assertEqual(fetch.call_count, 4)
            os.utime(path, (0, 0))
            fetch.side_effect = OSError
            self.assertEqual(self.api.get_part_photo("C123"), item)
            self.assertEqual(fetch.call_count, 5)
            self.assertEqual(self.api.get_part_photo("C124")["status"], "unavailable")
        photo = item.pop("photo")
        self.assertEqual(item, dict(ok=True, code="C123", status="ok", model="FPC", brand="连接",
                                    package="SMD", datasheet_url=data["pdfUrl"], url=link))
        self.assertTrue(photo.startswith("data:image/jpeg;base64,"))
        with Image.open(io.BytesIO(base64.b64decode(photo.split(",")[1]))) as pic:
            self.assertEqual((pic.format, pic.size), ("JPEG", (360, 180)))

    @patch("src.api.bridge.build_opener")
    def test_catalog_rejects_untrusted_or_oversize(self, opener):
        fetch = opener.return_value.open
        def detail(url):
            return io.BytesIO(json.dumps(dict(result=dict(productModel="FPC", productImages=[url]))).encode())

        fetch.side_effect = [detail("https://assets.lcsc.com@evil.org/front.jpg"),
                             io.BytesIO(b"x" * (2 * 1024**2 + 1)),
                             detail("https://assets.lcsc.com/front.jpg"),
                             io.BytesIO(b"x" * (5 * 1024**2 + 1))]
        with patch.dict(os.environ, LOCALAPPDATA=str(self.path.parent)), patch(
                "src.agent_lab.catalog93.miniature") as miniature:
            for count in (1, 2, 4):
                self.assertEqual(self.api.get_part_photo("C123")["status"], "unavailable")
                self.assertEqual(fetch.call_count, count)
            miniature.assert_not_called()
        self.assertFalse((self.path.parent / "ForgeLab/catalog93/C123.json").exists())

    @patch("webbrowser.open", return_value=True)
    def test_external_urls(self, browse):
        url = "https://example.org/文档.pdf"
        with patch("socket.getaddrinfo", return_value=[(socket.AF_INET, 1, 6, "", ("8.8.8.8", 443))]):
            self.assertEqual(self.api.open_external_url(url), dict(ok=True, url=url))
        for bad in ("file:///a", "javascript:alert(1)", "data:text/html,x", "http://127.0.0.1",
                    "http://[::1]", "http://10.0.1.2", "http://localhost", "http://user@example.org"):
            self.assertFalse(self.api.open_external_url(bad)["ok"], bad)
        with patch("socket.getaddrinfo", return_value=[(socket.AF_INET, 1, 6, "", ("192.168.0.1", 443))]):
            self.assertFalse(self.api.open_external_url(url)["ok"])
        browse.assert_called_once_with(url)

    def test_native_preferences(self):
        key = self.save_project()
        Projects(self.path).preference64("star:" + key, False)
        before = self.path.read_bytes()
        self.assertEqual(self.api.toggle_star(key), dict(ok=True, star=True))
        self.assertEqual(before, self.path.read_bytes())
        self.assertTrue(ForgeLabApi(self.path).list_projects()["items"][0]["star"])
        self.assertTrue(self.api.open_project(key)["project"]["star"])
        self.assertEqual(self.api.toggle_star(key), dict(ok=True, star=False))

    def test_legacy_database_without_auxiliary_tables(self):
        key = self.save_project()
        self.execute("DROP TABLE previous110")
        before = self.path.read_bytes()
        self.assertTrue(self.api.toggle_star(key)["star"])
        self.api.save_app_config({"theme": "dark"})
        api = ForgeLabApi(self.path)
        self.assertTrue(api.list_projects()["items"][0]["star"])
        self.assertTrue(api.open_project(key)["project"]["star"])
        self.assertFalse(api.toggle_star(key)["star"])
        self.assertEqual(self.path.read_bytes(), before)

    def test_invalid_missing_and_corrupt(self):
        key = self.save_project()
        for value in (None, "", " ", "bad", "0" * 32):
            for method in (self.api.toggle_star, self.api.open_project):
                result = method(value)
                self.assertFalse(result["ok"])
                self.assertTrue(result["error"])
        self.execute("UPDATE projects SET assets=?", b"invalid")
        self.assertFalse(self.api.open_project(key)["ok"])

    def test_bad_summary_still_allows_inspection(self):
        key = self.save_project()
        self.execute("UPDATE projects SET summary=?", encode(dict(title="另一项目", pos=1, verified=1)))
        self.assertTrue(self.api.open_project(key)["project"]["read_only_warning"])
        self.execute("UPDATE projects SET summary=?", b"invalid")
        self.assertEqual(self.api.list_projects()["items"][0]["status_badge"], "存档异常")
        self.assertTrue(self.api.open_project(key)["project"]["read_only_warning"])

    def test_window_controls(self):
        from src.api.launcher import main
        for args in ([], ["--native-frame"]):
            webview = Mock()
            with patch.dict(sys.modules, webview=webview):
                self.assertEqual(main(args), 0)
            options = webview.create_window.call_args.kwargs
            self.assertEqual(options["frameless"], not args)
            self.assertFalse(options["easy_drag"])
            self.assertEqual(options["js_api"].window_info()["frameless"], not args)
        self.assertFalse(self.api.window_minimize()["ok"])
        win = Mock()
        self.api._set_window(win, frameless=True)
        self.assertEqual(self.api.window_info(), dict(ok=True, frameless=True, maximized=False))
        self.assertTrue(self.api.window_minimize()["ok"])
        self.assertTrue(self.api.window_toggle_maximize()["maximized"])
        self.assertFalse(self.api.window_toggle_maximize()["maximized"])
        self.assertTrue(self.api.window_close()["ok"])
        for action in (win.minimize, win.maximize, win.restore, win.destroy):
            action.assert_called_once_with()

    @patch.object(live, "sessions", return_value=[dict(id="s")])
    @patch.object(live, "invoke")
    @patch.object(live, "identify", side_effect=ValueError)
    @patch.object(multiple, "capture_one")
    def test_multi_board_restart(self, capture, identify, invoke, sessions):
        self.save_project()
        before = self.path.read_bytes()
        items = [dict(uuid=str(i), name=n) for i, n in enumerate(["主板", "副板", "空板"])]
        invoke.return_value = dict(project="p", title="整机", items=items)
        tree = self.api.eda_list_project_boards("s")
        invoke.assert_called_once_with("s", multiple.TREE)
        self.assertEqual(tree["active_uuid"], "")
        self.assertEqual(tree["items"], items)
        other = self.snapshot()
        other["lines"][0]["code"] = "C456"
        capture.side_effect = [({}, {}, [], self.snapshot("主板")), ({}, {}, [], other), ValueError()]
        result = self.api.eda_import_active("s")
        self.assertTrue(result["saved"])
        self.assertEqual(result["skipped_boards"], ["空板"])
        self.assertEqual(result["imported_boards"], 2)
        detail = result["project"]
        self.assertIn("FPC1", detail["risk_highlights"][0])
        self.assertEqual(len(detail["board_geometries"]), 2)
        self.assertEqual(detail["read_only_warning"], "")
        api = ForgeLabApi(self.path)
        new, old = api.list_projects()["items"]
        self.assertTrue(new["deletable"])
        self.assertFalse(old["deletable"])
        self.assertEqual(new["status_badge"], "已对齐 EDA")
        self.assertEqual(api.health()["project_count"], 2)
        self.assertEqual(api.open_project(new["key"])["project"], detail)
        self.assertEqual(self.path.read_bytes(), before)

    def import_snapshot(self, model, key=""):
        path = self.path.with_name("input.json")
        path.write_text(json.dumps(model), encoding="utf8")
        return self.api.import_local_board(str(path), target_project_key=key)

    def test_append_replace_and_star(self):
        key = self.import_snapshot(self.snapshot())["project"]["key"]
        self.assertRegex(key, "^next:[a-f0-9]{16}$")
        self.assertTrue(self.api.toggle_star(key)["star"])
        model = self.snapshot("主板")
        model["lines"][0]["model"] = "另一型号"
        detail = self.import_snapshot(model, key)["project"]
        self.assertIn("跨板", detail["risk_highlights"][0])
        self.assertTrue(self.import_snapshot(self.snapshot("主板"), key)["saved"])
        detail = ForgeLabApi(self.path).open_project(key)["project"]
        self.assertTrue(detail["star"])
        self.assertNotIn("跨板", str(detail["risk_highlights"]))
        self.assertEqual(detail["stats"], dict(board_count=2, pad_count=4,
                                               bom_group_count=2, source_count=2))

    def test_delete_only_next(self):
        old = self.save_project()
        before = self.path.read_bytes()
        key = self.import_snapshot(self.snapshot())["project"]["key"]
        for bad in (old, "next:../projects.db", "next:" + "A" * 16, "next:123"):
            self.assertFalse(self.api.delete_project(bad)["ok"])
            self.assertFalse(self.import_snapshot(self.snapshot(), bad)["ok"])
        self.assertTrue(self.api.delete_project(key)["ok"])
        self.assertFalse(self.api.open_project(key)["ok"])
        self.assertEqual(self.path.read_bytes(), before)

    @patch("src.web_intake.public_page._fetch_public")
    def test_public_project_lifecycle(self, fetch):
        url = "https://example.org/device"
        fetch.return_value = ("<title>开发板</title><article>这个项目硬件版本V1，固件版本V2，请核对对应的版本。"
                              "<a href='https://pan.baidu.com/s/private'>资料包</a>"
                              "<table><tr><th>型号</th><th>数量</th><th>位号</th></tr>"
                              "<tr><td>RP2040</td><td>1</td><td>U1</td></tr></table></article>", "text/html")
        result = self.api.import_public_url(url)
        self.assertTrue(result["saved"])
        detail = result["project"]
        key = detail["key"]
        self.assertEqual(detail["boards"], [])
        self.assertEqual(detail["board_geometries"], {})
        self.assertEqual(detail["status_badge"], "公开资料 · 待连 EDA")
        self.assertIn("V1", detail["risk_highlights"])
        self.assertEqual(detail["bom_preview"][0]["name"], "RP2040")
        self.assertGreater(len(detail["sources"]), 1)
        self.assertEqual(detail["url"], url)
        api = ForgeLabApi(self.path)
        self.assertEqual(api.open_project(key)["project"], detail)
        row, = api.list_projects()["items"]
        self.assertEqual(row["status_badge"], detail["status_badge"])
        self.assertFalse(row["has_board"])
        self.assertTrue(self.import_snapshot(self.snapshot(), key)["saved"])
        merged = api.open_project(key)["project"]
        self.assertEqual(merged["key"], key)
        self.assertEqual(merged["risk_highlights"][:len(detail["risk_highlights"])], detail["risk_highlights"])
        self.assertIn("不在快照 BOM 的位号 R2", merged["risk_highlights"])
        for field in ("url", "overview_summary", "bom_items"):
            self.assertEqual(merged[field], detail[field])
        for source in detail["sources"]:
            self.assertIn(source, merged["sources"])
        self.assertEqual([r["name"] for r in merged["bom_preview"]], ["连接器"])
        self.assertEqual(api.list_projects()["items"][0]["status_badge"], "已对齐 EDA")
        fetch.assert_called_once_with(url)
        self.assertFalse(self.path.exists())

    @patch("src.web_intake.public_page._fetch_public")
    def test_public_project_rejects_failure(self, fetch):
        from src.web_intake.public_page import FetchError
        for url in ("http://127.0.0.1", "https://pan.baidu.com/s/abc", "https://example.org/file.zip"):
            self.assertFalse(self.api.import_public_url(url)["ok"])
        fetch.assert_not_called()
        fetch.side_effect = FetchError("需要登录")
        result = self.api.import_public_url("https://example.org/a")
        self.assertFalse(result["ok"])
        self.assertIn("需要登录", result["error"])
        self.assertFalse(self.api.list_projects()["items"])

    def test_export_sets(self):
        board = self.snapshot()
        board["lines"][0].update(model="=TEST", qty=2, refs=["FPC1", "R2"])
        key = self.import_snapshot(board)["project"]["key"]
        path = self.path.with_suffix(".csv")
        for n in (True, 0, -1, 1001, 1.0, "3"):
            self.assertFalse(self.api.export_bom_csv(key, "副板", str(path), n)["ok"])
        self.assertFalse(path.exists())
        self.assertTrue(self.api.export_bom_csv(key, "副板", str(path), multiplier=3)["ok"])
        with path.open(encoding="utf-8-sig", newline="") as stream:
            header, row = csv.reader(stream)
        self.assertEqual(header[4:7], ["数量", "总采购量(×3套)", "立创编号"])
        self.assertEqual(row[4:7], ["2", "6", "C123"])
        self.assertEqual(row[2], "'=TEST")

    def test_export_bom(self):
        key = self.import_snapshot([self.snapshot(), self.snapshot("主板")])["project"]["key"]
        path = self.path.with_suffix(".csv")
        self.assertTrue(self.api.export_bom_csv(key, "主板", str(path))["ok"])
        self.assertTrue(path.read_bytes().startswith(bytes.fromhex("efbbbf")))
        with path.open(encoding="utf-8-sig", newline="") as stream:
            header, row = csv.reader(stream)
        self.assertEqual(header, "板件,位号,器件型号,封装,数量,立创编号,状态,备注".split(","))
        self.assertEqual(row[:6], ["主板", "FPC1", "连接器", "SMD", "1", "C123"])
        old = self.save_project()
        path = path.with_name("all.csv")
        self.assertTrue(self.api.export_bom_csv(old, dest_path=str(path))["ok"])
        self.assertEqual(len(path.read_text(encoding="utf-8-sig").splitlines()), 127)

    def test_failed_append_is_atomic(self):
        original = self.import_snapshot(self.snapshot())["project"]
        with patch("src.api.bridge.os.replace", side_effect=OSError):
            self.assertFalse(self.import_snapshot(self.snapshot("主板"), original["key"])["ok"])
        folder = self.path.parent / "next_projects"
        (folder / "aaaaaaaaaaaaaaaa.json").write_text("{}", encoding="utf8")
        self.assertEqual(self.api.health()["project_count"], 1)
        self.assertEqual(self.api.open_project(original["key"])["project"], original)

    def ai_payload(self):
        model = self.snapshot()
        key = self.import_snapshot(model)["project"]["key"]
        return dict(project_key=key, board_id="副板", selected_ref="FPC1",
                    question="FPC1 焊接注意什么？", soldered_refs=["R2"])

    def private_png(self):
        from PIL import Image
        png = io.BytesIO()
        exif = Image.Exif()
        exif[274] = 6
        exif[315] = "private-author"
        Image.new("RGBA", (1600, 900), "white").save(png, "PNG", exif=exif)
        return png.getvalue()

    def assert_clean_image(self, url):
        from PIL import Image
        self.assertTrue(url.startswith("data:image/jpeg;base64,"))
        self.assertLessEqual(len(url), 600 * 1024)
        blob = base64.b64decode(url.split(",")[1], validate=True)
        self.assertNotIn(b"private-author", blob)
        with Image.open(io.BytesIO(blob)) as image:
            self.assertEqual((image.format, image.mode, image.size), ("JPEG", "RGB", (720, 1280)))
            self.assertFalse(image.getexif())

    def test_pick_copilot_image(self):
        window = Mock()
        self.api._set_window(window)
        path = self.path.with_name("photo.png")
        with patch.dict(sys.modules, webview=Mock()):
            window.create_file_dialog.return_value = ()
            self.assertEqual(self.api.pick_copilot_image(), dict(ok=True, cancelled=True))
            window.create_file_dialog.return_value = (str(path),)
            path.write_bytes(self.private_png())
            image = self.api.pick_copilot_image()["image"]
            self.assertEqual((image["name"], image["width"], image["height"]), ("photo.png", 720, 1280))
            self.assert_clean_image(image["data_url"])
            with path.open("wb") as stream:
                stream.truncate(8*1024**2 + 1)
            self.assertFalse(self.api.pick_copilot_image()["ok"])

    @patch("src.api.copilot.vault.read", return_value="")
    @patch("src.api.copilot.compatible._request")
    def test_copilot_vision(self, request, read):
        payload = dict(self.ai_payload(), image_data_url="data:image/png;base64," +
                       base64.b64encode(self.private_png()).decode("ascii"))
        for bad in ("data:image/png;base64,YWJj", "https://example.org/a.png",
                    payload["image_data_url"].replace("png", "jpeg"), "data:image/webp;base64,!"):
            invalid = dict(payload, image_data_url=bad)
            for method in (self.api.copilot_chat, self.api.copilot_preview):
                self.assertIn("图片格式不受支持", method(invalid)["error"])
        local = self.api.copilot_chat(payload)
        self.assertTrue(local["answer"].startswith("当前未配置支持识图的在线模型"))
        self.api.save_ai_config(dict(provider="qwen", model="qwen-plus", api_key="private-test-credential"))
        preview = self.api.copilot_preview(payload)["preview"]
        self.assertNotIn("base64", json.dumps(preview))
        parts = preview["messages"][-1]["content"]
        self.assertIn("已附图片 · JPEG 720×1280", parts[1]["image_url"]["url"])
        request.assert_not_called()
        request.return_value = (200, b'{"choices":[{"message":{"content":"ok"}}]}')
        self.assertTrue(self.api.copilot_chat(payload)["ok"])
        sent = json.loads(request.call_args.args[2])["messages"][-1]["content"]
        self.assertEqual(sent[0], parts[0])
        self.assertEqual([part["type"] for part in sent], ["text", "image_url"])
        self.assert_clean_image(sent[1]["image_url"]["url"])
        request.return_value = (400, b"")
        self.assertIn("可能不支持识图", self.api.copilot_chat(payload)["error"])
        self.assertNotIn("识图", self.api.copilot_chat(self.ai_payload())["error"])

    @patch("src.api.copilot.vault.read")
    def test_ai_status_vault(self, read):
        secret = "oc_sk_" + "x" * 24
        read.side_effect = lambda p: secret if p == "go" else ""
        result = self.api.get_ai_status()
        self.assertNotIn(secret, json.dumps(result))
        status = result["status"]
        self.assertEqual((status["provider"], status["key_source"]), ("go", "vault"))
        self.assertEqual(status["vault_saved"], dict(go=True, deepseek=False))
        self.assertEqual(len(status["presets"]), 5)
        saved = self.api.save_ai_config(dict(provider="go", model="flash", clear_key=True))
        self.assertFalse(saved["status"]["has_key"])
        self.assertTrue(saved["status"]["vault_saved"]["go"])

    @patch("src.api.copilot.vault.read", return_value="")
    @patch("src.api.copilot.vault.store", side_effect=ValueError)
    @patch("socket.getaddrinfo", side_effect=AssertionError)
    def test_ai_config(self, dns, store, read):
        self.api.save_app_config(dict(theme="dark"))
        secret = "private-test-credential"
        config = dict(provider="openai", model="gpt-4o-mini", api_key=secret)
        for url in ("file:///x", "http://example.org", "https://localhost/v1", "https://10.1.2.3",
                    "https://x.local", "https://x.org?token=x", "https://x.org/" + secret):
            self.assertFalse(self.api.save_ai_config(dict(config, base_url=url))["ok"])
        for fields in (dict(provider="other"), dict(model="../ bad"), dict(model=secret)):
            self.assertFalse(self.api.save_ai_config(dict(config, **fields))["ok"])
        result = self.api.save_ai_config(config)
        self.assertEqual(result["status"]["key_source"], "local" if os.name == "nt" else "session")
        self.assertNotIn(secret, json.dumps(result))
        changed = self.api.save_ai_config(dict(provider="openai", model="m", base_url="https://api.example.org"))
        self.assertFalse(changed["status"]["has_key"])
        with patch("src.api.copilot._protect", side_effect=OSError):
            fallback = self.api.save_ai_config(dict(config, provider="deepseek", remember_in_vault=True))
        store.assert_not_called()
        self.assertIn("失败", fallback["notice"])
        self.assertEqual(fallback["status"]["key_source"], "session")
        disk = self.path.with_name("next_ui_config.json").read_text(encoding="utf8")
        self.assertNotIn(secret, disk)
        self.assertNotIn("api_key", disk)
        self.assertEqual(json.loads(disk)["theme"], "dark")
        dns.assert_not_called()
        dns.side_effect = None
        dns.return_value = [(2, 1, 6, "", ("192.168.1.2", 443))]
        with patch("socket.create_connection") as connect:
            self.assertFalse(self.api.copilot_chat(dict(question="查看板件"))["ok"])
            dns.assert_called_once()
            connect.assert_not_called()

    @unittest.skipUnless(os.name == "nt", "需要 Windows DPAPI")
    @patch("src.api.copilot.vault.read", return_value="developer-fallback-secret")
    @patch("src.api.copilot.vault.store")
    def test_ai_local_dpapi(self, store, read):
        from src.agent_lab.app_snapshot import protect
        path = self.path.with_name("next_ai_keys.dat")
        config = self.path.with_name("next_ui_config.json")
        providers = ["deepseek", "go", "qwen", "glm", "openai"]
        keys = {p: "private-local-credential-" + p for p in providers}
        for p in providers:
            result = self.api.save_ai_config(dict(provider=p, model="test-model", api_key=keys[p],
                                                  remember_in_vault=True))
            self.assertEqual(result["notice"], "密钥已加密保存在本地目录。")
            self.assertNotIn(keys[p], str(result))
            status = ForgeLabApi(self.path).get_ai_status()["status"]
            self.assertTrue(status["has_key"])
            self.assertEqual(status["key_source"], "local")
        blob = path.read_bytes()
        records = json.loads(protect(blob, True))
        for p, key in keys.items():
            self.assertNotIn(key.encode(), blob)
            self.assertNotIn(key.encode(), config.read_bytes())
            self.assertEqual(records[p]["key"], key)
        changed = self.api.save_ai_config(dict(provider="openai", model="test-model",
                                                base_url="https://api.example.org/v1"))
        self.assertFalse(changed["status"]["has_key"])
        for p in providers:
            result = self.api.save_ai_config(dict(provider=p, model="test-model", clear_key=True))
            self.assertEqual(result["notice"], "已清除本地保存的密钥。")
            self.assertEqual(self.api.get_ai_status()["status"]["key_source"], "none")
            self.assertNotIn(p, json.loads(protect(path.read_bytes(), True)))
        self.assertEqual(json.loads(protect(path.read_bytes(), True)), {})
        store.assert_not_called()

    @patch("src.api.copilot.vault.read", return_value="")
    @patch("src.api.copilot.compatible._request")
    def test_copilot_local(self, request, read):
        payload = self.ai_payload()
        payload["demo_project"] = dict(bom_preview=[dict(refs=["FAKE"])])
        result = self.api.copilot_chat(payload)
        self.assertEqual(result["mode"], "local")
        self.assertIn("C123", result["answer"])
        self.assertIn("触点", result["answer"])
        self.assertEqual(result["actions"][0]["refs"], ["FPC1"])
        request.assert_not_called()

    @patch("src.api.copilot.vault.read", return_value="")
    @patch("src.api.copilot.compatible._request")
    def test_copilot_actions(self, request, read):
        secret = "private-test-credential"
        self.api.save_ai_config(dict(provider="qwen", model="qwen-plus", api_key=secret))
        valid = dict(type="highlight_refs", refs=["FPC1"], label="定位")
        items = [valid, dict(valid, refs=["U999"]), dict(valid, type="delete_project"),
                 dict(valid, type="mark_soldered", refs=["FPC1", "FAKE"]),
                 dict(type="switch_view", view="任意页面", mode_3d=True, label="切换"),
                 dict(type="filter_bom", query="", status="unknown", label="筛选")]
        content = "先核对方向。\n```forgelab-actions\n" + json.dumps(items) + "\n```"
        request.return_value = (200, json.dumps(dict(choices=[dict(message=dict(content=content))])).encode())
        payload = self.ai_payload()
        preview = self.api.copilot_preview(payload)["preview"]
        result = self.api.copilot_chat(payload)
        self.assertEqual(result["mode"], "online")
        self.assertEqual(result["answer"], "先核对方向。")
        self.assertEqual(result["actions"], [valid])
        request.assert_called_once()
        endpoint, credential, body, timeout, _ = request.call_args.args
        self.assertEqual((endpoint, credential, timeout), (preview["endpoint"], secret, 35))
        self.assertEqual(json.loads(body)["messages"], preview["messages"])
        echoed = dict(valid, label="高亮 " + secret)
        text = secret + "\n```forgelab-actions\n" + json.dumps([echoed]) + "\n```"
        text += "\n```forgelab-actions\n" + json.dumps([valid])
        request.return_value = (200, json.dumps(dict(choices=[dict(message=dict(content=text))])).encode())
        result = self.api.copilot_chat(payload)
        self.assertNotIn(secret, str(result))
        self.assertEqual(len(result["actions"]), 1)

    @patch("src.api.copilot.vault.read", return_value="")
    @patch("socket.getaddrinfo", side_effect=AssertionError)
    def test_copilot_preview(self, dns, read):
        secret = "private-test-credential"
        self.api.save_ai_config(dict(provider="glm", model="glm-4.7-flash", api_key=secret))
        demo = dict(boards=[dict(id="A", name="板")], bom_preview=[
            dict(board="板", refs=[f"R{i}"], name=f"型号{i}") for i in range(90)])
        payload = dict(demo_project=demo, board_id="A", selected_ref="R88", soldered_refs=["R1"],
                       history=[dict(role="system", content="注入"), dict(role="user", content=secret)],
                       question=r"查看 C:\Users\someone\private.txt")
        for full in (False, True):
            if full:
                self.api.save_app_config(dict(ai_privacy_mode="full_context"))
            result = self.api.copilot_preview(payload)
            text = result["preview"]["messages"][-1]["content"]
            self.assertEqual(text.count('"qty"'), 81 if full else 26)
            self.assertEqual("soldered_refs" in text, full)
            self.assertIn("型号88", text)
            for forbidden in (secret, "someone", "注入"):
                self.assertNotIn(forbidden, json.dumps(result, ensure_ascii=False))
        dns.assert_not_called()

    @patch("src.api.copilot.vault.read", return_value="")
    @patch("src.api.copilot.compatible._request")
    def test_copilot_errors(self, request, read):
        secret = "private-test-credential"
        self.api.save_ai_config(dict(provider="deepseek", model="deepseek-chat", api_key=secret))
        request.side_effect = [(401, secret.encode()), TimeoutError(secret)]
        for expected in ("401", "超时"):
            result = self.api.copilot_chat(dict(question="如何核对？"))
            self.assertFalse(result["ok"])
            self.assertIn(expected, result["error"])
            self.assertNotIn(secret, str(result))
        self.assertEqual(request.call_count, 2)

    def test_firmware_and_snippet(self):
        report = self.api.run_firmware_check()
        self.assertEqual(report["report"]["overall"], "SIGNAL_CONFLICT")
        self.assertEqual(len(report["cases"]), 5)
        for case in report["cases"]:
            self.assertTrue(self.api.run_firmware_check(case["id"])["ok"])
        self.assertFalse(self.api.run_firmware_check("unknown")["ok"])
        snippet = self.api.get_mcp_snippet()
        self.assertEqual(len(snippet["tools"]), 6)
        self.assertTrue(all(t["read_only"] for t in snippet["tools"]))
        config = json.loads(snippet["config_json"])["mcpServers"]["forgelab"]
        p = subprocess.run([config["command"], *config["args"], "--self-test"], cwd=self.path.parent,
                           capture_output=True, check=True, timeout=15)
        self.assertEqual(json.loads(p.stdout)["tool_count"], 6)

    @patch("src.agent_lab.flash_coach.ports", return_value={"COM11": "USB 串口", "COM3": "蓝牙"})
    @patch("src.agent_lab.esp_station.executable", return_value="test")
    @patch("src.agent_lab.esp_station.detect")
    def test_serial_read_only(self, detect, exe, ports):
        self.assertTrue(self.api.list_serial_ports()["items"][1]["bluetooth"])
        for bad in (None, "COM0", "COM1\n", "COM123456", "COM1 --erase"):
            self.assertFalse(self.api.probe_esp_chip(bad)["ok"])
        exe.assert_not_called()
        detect.return_value = (dict(port="COM11", chip="ESP32-S3", revision="0.1", mb=8,
                                    psram="8MB", version="5.1", mac="private"), "private")
        result = self.api.probe_esp_chip("COM11")
        self.assertEqual(result["device"]["mb"], 8)
        self.assertNotIn("private", str(result))
        detect.assert_called_once_with("test", "COM11")
        detect.side_effect = ValueError("private")
        self.assertFalse(self.api.probe_esp_chip("COM11")["ok"])

    def diagnostic_payload(self):
        def point(ref, net, low, high, nominal):
            return dict(red=[ref, "1", 1, 0, 0], black=[ref, "2", 1, 8, 0],
                        net=net, expected_min=low, expected_max=high, nominal=nominal)
        rail = dict(id="rail-0", ic="U3", kind="boost", related_refs=["L1", "D3", "U3", "C13"],
                    output_refs=["FPC1"], points=[point("C1", "VCC", 3, 3.6, 3.3),
                                                point("C13", "+10V", 9, 11, 10)])
        geo = dict(rails=[rail], nets={"MOSI": dict(ends=[["FPC1", "1", 1, 0, 0]])},
                   pads={"FPC1": [dict(pin=str(i), x=i*.5, y=0) for i in range(8)],
                         "R9": [dict(pin="1", x=0, y=0)]})
        project = dict(boards=[dict(id="a", name="主板"), dict(id="b", name="副板")],
                       board_geometries={"a": geo}, bom_preview=[
                           dict(board="主板", refs=["FPC1"], qty=2, name="A", footprint="FPC", lcsc=""),
                           dict(board="副板", refs=["FPC1"], qty=1, name="B", footprint="FPC", lcsc="C2")])
        return dict(project_key="demo", board_id="a", demo_project=project, selected_ref="FPC1")

    def test_meter_steps(self):
        payload = self.diagnostic_payload()
        for values, status, index, refs in [
            ([], "need_input", 0, ["C1"]), ([0, 10], "fault_input", 0, ["C1", "U3"]),
            ([4], "fault_input", 0, ["C1", "U3"]), (["3.29 V"], "need_input", 1, ["C13"]),
            ([3.29, "180 mV"], "fault_stage", 1, ["L1", "D3", "U3", "C13"]),
            ([3, 8], "fault_stage", 1, ["L1", "D3", "U3", "C13"]),
            ([3.29, 9.96], "ok", 1, ["FPC1"])]:
            verdict = self.api.evaluate_multimeter(dict(payload, readings=values))["verdict"]
            self.assertEqual((verdict["status"], verdict["next_step_index"], verdict["suspect_refs"]),
                             (status, index, refs))
            self.assertIn("离线模拟", verdict["ai_prompt"])
            if "180 mV" in values:
                self.assertEqual(verdict["readings_v"], [3.29, .18])

    def test_meter_invalid(self):
        payload = self.diagnostic_payload()
        for value in (-1, "60001 mV", 61):
            v = self.api.evaluate_multimeter(dict(payload, readings=[3, value]))["verdict"]
            self.assertEqual(v["status"], "out_of_range")
        for value in ("3V+2V", True, float("nan"), "inf", "3 A"):
            self.assertFalse(self.api.evaluate_multimeter(dict(payload, readings=[value]))["ok"])
        self.assertFalse(self.api.evaluate_multimeter(dict(payload, rail_id="fake"))["ok"])

    def test_topology_saved(self):
        ev = coach66.snapshot66(self.snapshot())
        ev["tag87"] = "B2"
        pairs = [dict(red=p["red"], black=p["black"], gap=2.032, face=1)
                 for p in self.diagnostic_payload()["demo_project"]["board_geometries"]["a"]["rails"][0]["points"]]
        nets = {f"N{i}": dict(ends=[]) for i in range(90)}
        nets.update({"VCC": dict(ends=[pairs[0]["red"]]), "GND": dict(ends=[p["black"] for p in pairs]),
                     "+10V": dict(ends=[pairs[1]["red"], ["FPC1", "1", 1, 0, 0]]),
                     "MOSI": dict(ends=[], lines=[[1, 0, 0, 1, 1]], vias=[[1, 1]])})
        ev["view59"]["routes72"] = dict(nets=nets, rails74=[
            dict(kind="升压", target=10, ic="U3", refs=["U3", "L1", "D3"], points=pairs)])
        key = self.save_project(ev)
        geo = self.api.open_project(key)["project"]["board_geometries"]["B2"]
        self.assertEqual(len(geo["nets"]), 80)
        self.assertEqual(geo["nets"]["MOSI"]["vias"], [[1, 1]])
        self.assertEqual(geo["rails"][0]["kind"], "boost")
        payload = dict(project_key=key, board_id="B2", readings=[3.3, 10])
        verdict = self.api.evaluate_multimeter(payload)["verdict"]
        self.assertEqual(verdict["suspect_refs"], ["FPC1"])
        self.assertIn("用户录入", verdict["summary"])
        model = self.snapshot()
        for point in model["points"]:
            point["netNames"] = {point["pads"][0][0]: "SDA"}
        saved = self.import_snapshot(model)["project"]
        net = saved["board_geometries"]["副板"]["nets"]["SDA"]
        self.assertEqual(len(net["ends"]), 2)
        self.assertEqual(net["lines"], [])

    def test_sidecar_sources_and_notes(self):
        key = "tutorial:one"
        payload = dict(project_key=key, kind="link", title="手册", url="https://example.org", content="方向")
        added = self.api.add_project_source(payload)
        self.assertTrue(added["ok"])
        source = added["source"]
        self.assertRegex(source["id"], "^note:[0-9a-f]{12}$")
        self.assertEqual(ForgeLabApi(self.path).get_project_meta(key)["meta"]["custom_sources"], [source])
        for other in ("0" * 32, "next:abcd", "demo:one"):
            self.assertFalse(self.api.get_project_meta(other)["meta"]["custom_sources"])
        for invalid in (dict(project_key="../outside"), dict(kind="raw"), dict(url="file:///x"),
                        dict(content="a" * 8001), dict(title="a" * 121)):
            self.assertFalse(self.api.add_project_source(dict(payload, **invalid))["ok"])
        note = dict(project_key=key, board_id="a", refs=["fpc1", "R1"], note="下接", source_title="手册")
        notes = self.api.set_part_note(note)["meta"]["part_notes"]
        self.assertEqual(notes["a:FPC1"]["source_title"], "手册")
        self.assertEqual(notes["a:R1"]["note"], "下接")
        self.assertFalse(self.api.set_part_note(dict(note, note="a" * 301))["ok"])
        self.assertFalse(self.api.set_part_note(dict(note, note=""))["meta"]["part_notes"])
        self.assertFalse(self.api.delete_project_source(key, source["id"])["meta"]["custom_sources"])
        self.assertFalse(self.path.exists())
        path, = (self.path.parent / "next_meta").glob("*.json")
        path.write_bytes(b"{")
        self.assertEqual(self.api.get_project_meta(key)["meta"],
                         dict(custom_sources=[], part_notes={}, audit_overrides={}))
        self.assertFalse(self.api.add_project_source(payload)["ok"])
        self.assertEqual(path.read_bytes(), b"{")

    def test_sidecar_parallel_limit(self):
        def save(i):
            return self.api.add_project_source(dict(project_key="demo:a", kind="note", title=str(i)))["ok"]
        with ThreadPoolExecutor(8) as pool:
            self.assertEqual(sum(pool.map(save, range(53))), 50)
        sources = self.api.get_project_meta("demo:a")["meta"]["custom_sources"]
        self.assertEqual(len({s["id"] for s in sources}), 50)

    def test_sidecar_import(self):
        win = Mock()
        self.api._set_window(win)
        payload = dict(project_key="tutorial:one", kind="file")
        path = self.path.with_name("说明.md")
        with patch.dict(sys.modules, webview=Mock()):
            win.create_file_dialog.return_value = ()
            self.assertEqual(self.api.add_project_source(payload), dict(ok=True, cancelled=True))
            win.create_file_dialog.return_value = (str(path),)
            for data in (b"\xff", b"x" * (200 * 1024 + 1), b"\x00"):
                path.write_bytes(data)
                self.assertFalse(self.api.add_project_source(payload)["ok"])
            path.write_text("板" * 9000, encoding="utf-8-sig")
            source = self.api.add_project_source(payload)["source"]
            self.assertEqual((source["title"], source["content"]), (path.name, "板" * 8000))

    def test_audit_override_reversible(self):
        payload = dict(self.diagnostic_payload(), project_key="tutorial:one")
        before = self.api.run_board_audit(payload)["audit"]
        finding = next(f for f in before["findings"] if f["severity"] == "warn")
        change = dict(project_key=payload["project_key"], finding_key=finding["finding_key"], board="主板",
                      reason="设计指定", source_title="装配说明", active=True)
        for invalid in (dict(active=1), dict(reason=""), dict(reason="x" * 301), dict(source_title="x" * 121)):
            self.assertFalse(self.api.set_audit_override(dict(change, **invalid))["ok"])
        self.assertTrue(self.api.set_audit_override(change)["ok"])
        after = self.api.run_board_audit(payload)["audit"]
        self.assertEqual(after["score"], before["score"] + 5)
        self.assertEqual(after["counts"]["dismissed"], 1)
        self.assertEqual(after["counts"]["warn"], before["counts"]["warn"] - 1)
        self.assertIn("已按资料核实 1 项", after["summary"])
        dismissed, = [f for f in after["findings"] if f["dismissed"]]
        self.assertEqual(dismissed["finding_key"], finding["finding_key"])
        self.assertEqual((dismissed["dismiss_reason"], dismissed["dismiss_source"]), ("设计指定", "装配说明"))
        self.assertTrue(dismissed["dismissed_at"])
        self.assertTrue(self.api.set_audit_override(dict(change, active=False))["ok"])
        self.assertEqual(self.api.run_board_audit(payload)["audit"], before)

    @patch("src.api.copilot.vault.read", return_value="")
    @patch("src.api.copilot.compatible._request")
    def test_copilot_suggest_only(self, request, read):
        secret = "private-test-credential"
        self.api.save_ai_config(dict(provider="qwen", model="qwen-plus", api_key=secret))
        key = "tutorial:one"
        payload = dict(self.diagnostic_payload(), project_key=key, question="核对装配")
        self.api.add_project_source(dict(project_key=key, kind="note", title="装配说明",
                                         content=secret + "下接" * 800))
        before = self.api.set_part_note(dict(project_key=key, board_id="a", refs=["FPC1"], note="核对"))["meta"]

        def preview():
            text = self.api.copilot_preview(payload)["preview"]["messages"][-1]["content"]
            self.assertNotIn(secret, text)
            return json.loads(text.splitlines()[1])

        context = preview()
        self.assertEqual(len(context["custom_sources"][0]["content"]), 800)
        self.assertEqual(context["part_notes"]["a:FPC1"]["note"], "核对")
        active = context["active_audit_findings"]
        self.assertTrue(all(f["severity"] in ("warn", "error") for f in active))
        finding = next(f for f in active if f["severity"] == "warn")
        dismiss = dict(type="dismiss_audit_finding", finding_key=finding["finding_key"],
                       reason="设计指定", source_title="装配说明", label="核销")
        note = dict(type="update_part_note", refs=["FPC1"], note="下接", source_title="装配说明", label="备注")
        items = [dict(dismiss, finding_key="fake"), dict(dismiss, reason=" "), dict(dismiss, reason="x"*201),
                 dict(dismiss, source_title="x"*81), dict(note, refs=["FPC1", "fake"]), dict(note, note=""),
                 dict(note, refs=["FPC1"]*21), dict(note, active=True), dismiss, note]
        content = "核对方向。\n" + "```forgelab-actions\n" + json.dumps(items) + "\n```"
        request.return_value = (200, json.dumps(dict(choices=[dict(message=dict(content=content))])).encode())
        self.assertEqual(self.api.copilot_chat(payload)["actions"], [dismiss, note])
        self.assertEqual(self.api.get_project_meta(key)["meta"], before)
        self.api.set_audit_override(dict(dismiss, project_key=key, active=True))
        self.assertNotIn(finding, preview()["active_audit_findings"])
        self.assertEqual(self.api.copilot_chat(payload)["actions"], [note])

    def test_board_audit(self):
        payload = self.diagnostic_payload()
        project = payload["demo_project"]
        project["bom_preview"].append(dict(board="主板", refs=["R1", "R1"], qty=1, status="optional"))
        project["board_geometries"]["a"]["warning"] = "板框未闭合"
        audit = self.api.run_board_audit(payload)["audit"]
        self.assertEqual(audit["counts"], dict(error=2, warn=5, info=3, dismissed=0))
        self.assertEqual(audit["score"], 45)
        for text in ("孤立", "FPC1", "副板", "细间距", "万用表", "选装", "R9", "重复", "板框未闭合"):
            self.assertIn(text, str(audit["findings"]))

    @patch("src.api.copilot.vault.read", return_value="")
    @patch("src.api.copilot.compatible._request")
    def test_diagnostic_local(self, request, read):
        payload = self.diagnostic_payload()
        result = self.api.copilot_chat(dict(payload, question="黑屏怎么排查？MOSI 连到哪？"))
        self.assertEqual([a["type"] for a in result["actions"][:2]], ["open_multimeter", "trace_net"])
        self.assertIn("VCC", result["answer"])
        self.assertTrue(2 <= len(result["trace"]) <= 4)
        request.assert_not_called()

    @patch("src.api.copilot.vault.read", return_value="")
    @patch("src.api.copilot.compatible._request")
    def test_diagnostic_online(self, request, read):
        self.api.save_ai_config(dict(provider="qwen", model="qwen-plus", api_key="test-credential"))
        net = dict(type="trace_net", net="MOSI", label="追踪")
        meter = dict(type="open_multimeter", rail_id="", label="测量")
        actions = [dict(net, net="FAKE"), dict(meter, rail_id="bad"), net, meter]
        content = "核对走线。\n```forgelab-actions\n" + json.dumps(actions) + "\n```"
        request.return_value = 200, json.dumps(dict(choices=[dict(message=dict(content=content))])).encode()
        payload = dict(self.diagnostic_payload(), question="请说明")
        result = self.api.copilot_chat(payload)
        self.assertEqual(result["actions"], [net, meter])
        self.assertTrue(2 <= len(result["trace"]) <= 4)
        request.return_value = 200, b'{"choices":[{"message":{"content":"ok"}}]}'
        result = self.api.copilot_chat(dict(payload, question="供电电压"))
        self.assertEqual(result["actions"][0]["type"], "open_multimeter")

    def test_onboarding(self):
        self.assertFalse(self.api.save_app_config({"onboarding_done": 1})["ok"])
        self.assertTrue(self.api.save_app_config({"onboarding_done": True})["ok"])
        self.assertTrue(ForgeLabApi(self.path).get_app_config()["config"]["onboarding_done"])

    @unittest.skipUnless(os.name == "nt", "Win32")
    @patch("ctypes.windll.user32")
    def test_work_area_restore(self, user):
        win = Mock()
        win.native.Handle.ToInt64.return_value = 0x100001111
        self.api._set_window(win, frameless=True)
        def fill(rect, left, top, right, bottom):
            rect.left, rect.top, rect.right, rect.bottom = left, top, right, bottom
            return True
        user.GetWindowRect.side_effect = lambda h, r: fill(r._obj, -1600, 20, -380, 820)
        user.MonitorFromWindow.return_value = 0x100000003
        user.GetMonitorInfoW.side_effect = lambda h, r: fill(r._obj.work, -1920, 0, 0, 1040)
        self.assertTrue(self.api.window_toggle_maximize()["maximized"])
        self.assertEqual(user.SetWindowPos.call_args.args[2:], (-1920, 0, 1920, 1040, 20))
        self.assertFalse(self.api.window_toggle_maximize()["maximized"])
        self.assertEqual(user.SetWindowPos.call_args.args[2:], (-1600, 20, 1220, 800, 20))
        win.maximize.assert_not_called()

    def test_clean_parameters_cross_board(self):
        from src.api.copilot import _cleaner, _context
        clean = _cleaner([])
        for text in ("10uF / 16V", "**CL10A106KP8NNNC (10uF / 16V)**", "容量/耐压", "pcb_main/C1"):
            self.assertEqual(clean(text), text)
        for text in (r"C:\Users\private\file", "file:///private/data", r"\\host\private\data", "/Volumes/private/data"):
            self.assertNotIn("private", clean(text))
        payload = self.diagnostic_payload()
        context = _context(payload["demo_project"], payload, clean, False)[0]
        self.assertEqual(context["cross_board_refs"], [dict(board="副板", name="B", footprint="FPC", lcsc="C2")])

    def test_independent_numbering(self):
        payload = self.diagnostic_payload()
        project = payload["demo_project"]
        geo = project["board_geometries"]["a"]
        geo["warning"] = "  已读取 PCB 与 BOM，原理图连接须另行核对。 "
        geo["pads"] = {}
        rows = []
        for ref in ("R1", "C1", "L1", "FB1", "LED1", "D1", "RN1", "TP1", "H1", "PAD1", "MH1", "JP1", "SJ1"):
            geo["pads"][ref] = [dict(pin="1", x=0, y=0)]
            bare = ref.startswith(("TP", "H", "PAD", "MH", "JP", "SJ"))
            line = dict(board="主板", refs=[ref], qty=1, name="A", lcsc="" if bare else "C1", footprint="0402")
            rows.append(line)
            if not bare:
                rows.append(dict(line, board="副板", name="B"))
        project["bom_preview"] = rows
        audit = self.api.run_board_audit(payload)["audit"]
        self.assertEqual(audit["score"], 100)
        self.assertEqual([f["title"] for f in audit["findings"]].count("多板独立编号提醒"), 1)

    def test_manual_voltage(self):
        for v, expected in [(None, "need_input"), ("3280 mV", "ok"), ("3.6 V", "ok"),
                            ("2.9 V", "fault_stage"), (-1, "out_of_range"), (61, "out_of_range")]:
            manual = dict(ref="C1", net_label="3.3V 供电", expected_v=3.3, reading=v)
            verdict = self.api.evaluate_multimeter(dict(manual=manual))["verdict"]
            self.assertEqual(verdict["status"], expected)
            self.assertIn("C1", verdict["ai_prompt"])
        for v in (0, -1, 61, True, "nan"):
            self.assertFalse(self.api.evaluate_multimeter(dict(manual=dict(manual, expected_v=v)))["ok"])

    def test_automatic_rails(self):
        from src.api.diagnostics import meter, topology
        nets = dict(PGND=dict(ends=[[r, "2", 1, 0, 0] for r in ("C1", "C2")]))
        for name in ("5V", "+5V_VBUS", "VBUS", "VUSB", "12V", "3.3V"):
            geo = topology(dict(nets={**nets, name: dict(ends=[["C1", "1", 1, 3, 0]])}))
            point, = geo["rails"][0]["points"]
            self.assertEqual(meter(geo, dict(readings=[point["nominal"]]), True)["verdict"]["status"], "ok")
        for first, last, kind in (("VCC", "+10V", "boost"), ("+5V", "+3V3", "ldo")):
            geo = topology(dict(nets={**nets, first: dict(ends=[["C1", "1", 1, 3, 0], ["U1", "1", 1, 0, 0]]),
                                     last: dict(ends=[["C2", "1", 1, 4, 0], ["U1", "2", 1, 1, 0]])}))
            plan = geo["rails"][0]
            self.assertEqual((plan["kind"], plan["ic"]), (kind, "U1"))

    def test_tutorial_board(self):
        project = json.loads((ROOT / "frontend/src/api/tutorialBoard.json").read_text(encoding="utf8"))
        self.assertEqual(project["key"], "tutorial:esp32-devboard")
        geo = project["board_geometries"]["pcb_esp32"]
        self.assertEqual(len(geo["pads"]), 47)
        self.assertEqual(sum(map(len, geo["pads"].values())), 216)
        self.assertTrue({"C701342", "C105167", "C347222"} <= {r["lcsc"] for r in project["bom_preview"]})
        for pads in geo["pads"].values():
            for p in pads:
                self.assertTrue(67 <= p["x"] <= 319.5 and 20 <= p["y"] <= 103)
        self.assertEqual([len(geo["layers"][k]) for k in "12"], [305, 327])
        rail = geo["rails"][0]
        self.assertEqual((rail["kind"], rail["ic"]), ("ldo", "J4"))
        for p in rail["points"]:
            self.assertTrue(p["red"][0].startswith("C"))
            self.assertIn(p["red"], geo["nets"][p["net"]]["ends"])
            self.assertIn(p["black"], geo["nets"]["GND"]["ends"])
        payload = dict(demo_project=project, board_id="pcb_esp32", readings=[5, 3.3])
        audit = self.api.run_board_audit(payload)["audit"]
        self.assertGreaterEqual(audit["score"], 85)
        self.assertEqual(audit["counts"]["error"], 0)
        self.assertEqual(self.api.evaluate_multimeter(payload)["verdict"]["status"], "ok")

    def test_smoke_without_gui(self):
        self.save_project()
        result = subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", "src.api.launcher",
                                 "--smoke", "--db", str(self.path)], cwd=ROOT,
                                capture_output=True, encoding="utf-8", check=True, timeout=20)
        self.assertEqual(json.loads(result.stdout), dict(health=self.api.health(), project_count=1))
