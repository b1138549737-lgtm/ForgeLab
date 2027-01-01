"""离线验收。禁止访问真实串口、启动烧录工具或复制固件到设备。"""
import hashlib
import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from src.api import flash_tools as ft
from src.api.bridge import ForgeLabApi, ROOT
from src.agent_lab import esp_station


def uf2(fid, index=0, total=1):
    header = struct.pack("<8I", 0x0A324655, 0x9E5D5157, 0x2000, 0x10000000, 256, index, total, fid)
    return header + bytes(476) + struct.pack("<I", 0x0AB16F30)


def elf(machine, wide=False):
    endian = ">" if wide else "<"
    size = 64 if wide else 52
    ident = b"\x7fELF" + bytes([2 if wide else 1]*2 + [1]) + bytes(9)
    fmt = "HHI" + ("QQQ" if wide else "III") + "I6H"
    phsize = 56 if wide else 32
    return ident + struct.pack(endian+fmt, 2, machine, 1, 0x08000101, size, 0, 0, size,
                               phsize, 1, 0, 0, 0) + bytes(phsize)


def esp(chip):
    return b"\xe9\x01\x02\x20" + bytes(8) + struct.pack("<HB", chip, 3) + bytes(21)


class FlashTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.api = ForgeLabApi(self.root / "unused.db")

    def parse(self, name, blob, model=""):
        path = self.root / name
        path.write_bytes(blob)
        result = ft.inspect_firmware_file(path, [dict(name=model, refs=["U1"])])
        self.assertEqual(result["sha256"], hashlib.sha256(blob).hexdigest())
        self.assertEqual(result["size_bytes"], len(blob))
        return result

    def test_uf2_family_and_integrity(self):
        rp = uf2(0xE48BFF56)
        result = self.parse("p.uf2", rp, "RP2040")
        self.assertEqual(result["family"], "RP2040")
        self.assertEqual(result["compat_status"], "match")
        self.assertIn("BOOTSEL", result["flash_guide"]["method"])
        result = self.parse("p.uf2", uf2(0xC47E5767), "ESP32-C3-MINI-1-N4")
        self.assertEqual(result["family"], "ESP32-S3")
        self.assertEqual(result["compat_status"], "mismatch")
        self.assertEqual(self.parse("p.uf2", uf2(123))["compat_status"], "unknown")
        for bad in (rp[:-1], rp[:-4]+bytes(4), bytes(8)+rp[8:], uf2(1, 1), uf2(1, 0, 2)*2,
                    uf2(1, 0, 2)+uf2(2, 1, 2)):
            self.assertFalse(self.parse("p.uf2", bad)["format_valid"])
        self.assertIn("Hazard3", self.parse("p.uf2", uf2(0xE48BFF5A))["arch"])

    def test_elf_architecture_not_family(self):
        for machine, model, arch in ((40, "STM32F103", "ARM Cortex-M"), (243, "CH32V003", "RISC-V"),
                                     (94, "ESP32", "Xtensa"), (83, "ATmega328P", "AVR")):
            report = self.parse("x.elf", elf(machine, machine == 243), model)
            self.assertEqual(report["arch"], arch)
            self.assertEqual(report["e_entry"], 0x08000101)
            self.assertEqual(report["segment_count"], 1)
            self.assertEqual(report["compat_status"], "unknown")
        self.assertEqual(self.parse("x.elf", elf(94), "STM32F4")["compat_status"], "mismatch")
        self.assertFalse(self.parse("x.elf", b"\x7fELF")["format_valid"])
        self.assertFalse(self.parse("x.elf", elf(40)[:-1])["format_valid"])

    def test_hex_checksum_and_base(self):
        blob = b":020000040800F2\r\n:0400000001020304F2\r\n:00000001FF\r\n"
        report = self.parse("x.hex", blob, "STM32F103")
        self.assertEqual(report["base_address"], 0x08000000)
        self.assertEqual(report["payload_bytes"], 4)
        self.assertEqual(report["compat_status"], "unknown")
        self.assertIn("STM32", report["note"])
        damaged = self.parse("x.hex", blob.replace(b"04F2", b"04F3"))
        self.assertFalse(damaged["format_valid"])
        self.assertIn("第 2 行", damaged["error"])
        self.assertIn("校验和", damaged["error"])
        self.assertIn("低址", self.parse("x.hex", blob.split(b"\n", 1)[1])["note"])
        self.assertFalse(self.parse("x.hex", blob + blob)["format_valid"])

    def test_bin_and_limit(self):
        for chip, family in ((5, "ESP32-C3"), (9, "ESP32-S3")):
            report = self.parse("esp.bin", esp(chip), family+"-MINI-1")
            self.assertEqual(report["compat_status"], "match")
            self.assertEqual((report["flash_mode"], report["flash_size_mb"], report["min_rev"]), ("DIO", 4, 3))
        vector = struct.pack("<II", 0x20010000, 0x08000101)
        report = self.parse("arm.bin", vector, "STM32F103")
        self.assertEqual(report["confidence"], "heuristic")
        self.assertEqual(report["compat_status"], "unknown")
        self.assertIsNone(ft.detect_board_mcu([dict(model="RP2040"), dict(model="ESP32")]))
        path = self.root / "large.bin"
        with path.open("wb") as f:
            f.truncate((32 << 20)+1)
        with self.assertRaises(ValueError):
            ft.inspect_firmware_file(path)

    def test_manifest(self):
        data = esp(5)
        (self.root/"app.bin").write_bytes(data)
        spec = dict(extra_esptool_args=dict(chip="esp32c3"), flash_settings=dict(
            flash_size="4MB", flash_mode="dio", flash_freq="40m"), flash_files={"0x10000": "app.bin"})
        def inspect():
            return self.parse("flasher_args.json", json.dumps(spec).encode(), "ESP32-C3")
        report = inspect()
        self.assertEqual(report["compat_status"], "match")
        self.assertEqual(report["flash_files"]["0x10000"]["sha256"], hashlib.sha256(data).hexdigest())
        (self.root/"app.bin").write_bytes(esp(9))
        conflict = inspect()
        self.assertTrue(conflict["image_conflict"])
        self.assertEqual(conflict["compat_status"], "unknown")
        spec["flash_files"]["0"] = "missing.bin"
        self.assertFalse(inspect()["complete"])
        for name in ("../app.bin", r"..\x", "/x", r"C:\x", "app.bin:stream"):
            spec["flash_files"]["0"] = name
            self.assertFalse(inspect()["format_valid"])

    def test_static_picker_and_board_scope(self):
        path = self.root / "a.bin"
        path.write_bytes(esp(9))
        project = dict(boards=[dict(id="a", name="甲"), dict(id="b", name="乙")], bom_preview=[
            dict(id="a:0", name="ESP32-C3"), dict(id="b:0", name="ESP32-S3")])
        with patch.object(self.api, "_flash_pick", side_effect=["", path]):
            self.assertTrue(self.api.inspect_firmware_file({})["cancelled"])
            result = self.api.inspect_firmware_file(dict(board_id="b", demo_project=project))
            self.assertEqual(result["report"]["compat_status"], "match")

    def test_uf2_drive(self):
        path = self.root / "INFO_UF2.TXT"
        path.write_bytes(b"UF2 Bootloader v3\r\nModel: Raspberry Pi RP2\r\nBoard-ID: RPI-RP2\r\n")
        drive, = ft.detect_uf2_drives([self.root])
        self.assertEqual((drive["model"], drive["board_id"]), ("Raspberry Pi RP2", "RPI-RP2"))
        for bad in (b"\xff", b"Model: " + bytes(16384)):
            path.write_bytes(bad)
            self.assertEqual(ft.detect_uf2_drives([self.root]), [])

    def test_tools(self):
        folder = self.root / "Programs" / "Tools"
        with patch.dict(os.environ, LOCALAPPDATA=str(self.root), PATH=os.pathsep.join(
                [".", str(Path.cwd()), str(self.root / "import"), str(folder)])), patch.object(
                esp_station, "executable", return_value=self.root/"esptool.exe"), patch(
                "shutil.which", side_effect=lambda p: p if "picotool" in p else None) as which, patch.object(
                ft, "detect_uf2_drives", return_value=[]):
            tools = self.api.detect_flash_environment()["toolchains"]
        self.assertEqual({t["id"] for t in tools if t["available"]}, {"picotool", "esptool"})
        self.assertEqual(len(tools), 7)
        self.assertTrue(all(Path(c.args[0]).parent == folder.resolve() for c in which.call_args_list))
        self.assertNotIn(str(self.root), str(tools))

    def test_station_ticket_cancel(self):
        device = (dict(port="COM5", chip="ESP32-S3", mb=4), "virtual")
        def run(action, **kwargs):
            return self.api.esp_station_action(dict(action=action, port="COM5", **kwargs))
        with patch.object(esp_station, "executable"), patch.object(esp_station, "detect", return_value=device), \
                patch.object(esp_station, "load", return_value=("测试", [(0, "boot", b"x")])) as load, \
                patch.object(esp_station, "confirm", return_value=False) as confirm, \
                patch.object(esp_station, "program") as program, patch.object(
                    self.api, "_flash_pick", return_value="selected.bin"):
            self.assertTrue(run("probe")["ok"])
            ticket = run("inspect", file_path="untrusted.bin")["ticket"]
            self.assertEqual(load.call_args.args[1], "selected.bin")
            self.assertFalse(run("write")["ok"])
            self.assertFalse(run("write", ticket="wrong")["ok"])
            confirm.assert_not_called()
            self.assertTrue(run("write", ticket=ticket)["cancelled"])
            self.assertFalse(run("write", ticket=ticket)["ok"])
            confirm.assert_called_once()
            program.assert_not_called()

    def test_station_dialog_routes(self):
        window = Mock()
        self.api._set_window(window)
        window.create_file_dialog.return_value = ()
        self.api._station = Mock()
        self.api._station.run.side_effect = lambda action, **kw: dict(error="已取消。") if not kw["pick"]() else {}
        with patch.dict(sys.modules, webview=Mock()) as modules:
            for action in ("backup", "inspect", "restore", "update"):
                result = self.api.esp_station_action(dict(action=action, port="COM1", file_path="ignored.bin"))
                self.assertTrue(result["cancelled"])
                dialog = modules["webview"].FileDialog
                self.assertEqual(window.create_file_dialog.call_args.args[0],
                                 dialog.SAVE if action == "backup" else dialog.OPEN)

    def test_monitor_lifecycle(self):
        self.api._set_window(Mock())
        monitor = self.api._station.monitor = Mock()
        for action in ("start", "poll", "clear", "stop"):
            getattr(monitor, action).return_value = dict(lines=[], running=action != "stop", status=action)
        self.assertTrue(self.api.serial_monitor_start("COM1")["running"])
        monitor.start.assert_called_once_with("COM1", 115200)
        self.assertEqual(self.api.serial_monitor_poll()["status"], "poll")
        self.assertEqual(self.api.serial_monitor_clear()["lines"], [])
        self.assertFalse(self.api.serial_monitor_stop()["running"])
        self.assertTrue(self.api.window_close()["ok"])
        self.assertEqual(monitor.stop.call_count, 2)
        self.assertFalse(self.api.serial_monitor_start("COM1")["ok"])

    def test_monitor_close_timeout(self):
        window = Mock()
        self.api._set_window(window)
        self.api._station.monitor = Mock()
        self.api._station.monitor.stop.side_effect = TimeoutError
        self.assertFalse(self.api.window_close()["ok"])
        window.destroy.assert_not_called()

    def test_repository_firmware(self):
        files = list((ROOT / "examples/firmware/releases").rglob("*.bin"))
        if not files:
            self.skipTest("无仓库样本")
        for path in files:
            report = ft.inspect_firmware_file(path)
            self.assertEqual(report["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(report["size_bytes"], path.stat().st_size)

