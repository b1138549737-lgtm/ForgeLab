"""仅解析本地字节和检测工具存在性，不执行固件或工具。"""
import ctypes
import hashlib
import io
import json
import os
import re
import shutil
import struct
from pathlib import Path, PureWindowsPath

from src.agent_lab import esp_station

LIMIT = 32 << 20
ESP = {0: "ESP32", 2: "ESP32-S2", 5: "ESP32-C3", 9: "ESP32-S3", 13: "ESP32-C6", 16: "ESP32-H2"}
ARCH = {"ESP32": "Xtensa LX6", "ESP32-S3": "Xtensa LX7", "ESP32-S2": "Xtensa LX7",
        "ESP32-C3": "RISC-V", "ESP32-C6": "RISC-V", "ESP32-H2": "RISC-V",
        "RP2040": "ARM Cortex-M0+", "RP2350": "ARM Cortex-M33 / RISC-V Hazard3",
        "STM32": "ARM Cortex-M", "STM32F4": "ARM Cortex-M4", "STM32F1": "ARM Cortex-M3",
        "CH32V": "RISC-V", "GD32": "ARM / RISC-V", "nRF52": "ARM Cortex-M4",
        "nRF52840": "ARM Cortex-M4", "ATmega": "AVR"}
UF2 = {0xE48BFF56: "RP2040", 0xE48BFF59: "RP2350", 0xE48BFF5A: "RP2350",
       0xE48BFF5B: "RP2350", 0xC47E5767: "ESP32-S3", 0xBFDD4EEE: "ESP32-S2",
       0xD42BA06C: "ESP32-C3", 0x57755A57: "STM32F4", 0x5EE21072: "STM32F1",
       0x1B57745F: "nRF52840"}


def _read(path, limit=LIMIT):
    if not path.is_file() or path.stat().st_size > limit:
        raise ValueError("文件不存在或超过大小限制")
    with path.open("rb") as stream:
        blob = stream.read(limit + 1)
    if len(blob) > limit:
        raise ValueError("文件超过大小限制")
    return blob


def _family(model):
    match = re.search(r"(?<![A-Z0-9])(ESP32[-_ ]?(?:S3|S2|C3|C6|H2)|ESP32(?![-_ ]?[A-Z]\d)|"
                      r"RP2040|RP2350|STM32|CH32V|GD32|NRF52|ATMEGA)", model.upper())
    if match:
        code = re.sub("[-_ ]", "", match[1])
        return next(k for k in ARCH if k.upper().replace("-", "") == code)
    return ""


def detect_board_mcu(bom_rows):
    candidates = {}
    for row in bom_rows or ():
        if not isinstance(row, dict):
            continue
        for field in ("model", "name", "productModel", "value"):
            model = row.get(field)
            family = _family(model) if isinstance(model, str) else ""
            if family:
                refs = row.get("refs") or [row.get("ref", "")]
                ref = refs[0] if isinstance(refs, (list, tuple)) else refs
                candidates.setdefault(family, dict(family=family, arch=ARCH[family], ref=ref, model=model))
                break
    return next(iter(candidates.values())) if len(candidates) == 1 else None


def _uf2(blob):
    if not blob or len(blob) % 512:
        raise ValueError("UF2 不是完整的 512 字节块")
    seen = set()
    families = set()
    for pos in range(0, len(blob), 512):
        a, b, flags, _, size, index, total, fid = struct.unpack_from("<8I", blob, pos)
        if (a, b) != (0x0A324655, 0x9E5D5157) or struct.unpack_from("<I", blob, pos+508)[0] != 0x0AB16F30:
            raise ValueError("UF2 块魔数错误")
        if total != len(blob)//512 or index >= total or index in seen or not 0 < size <= 476:
            raise ValueError("UF2 块号、总数或载荷长度错误")
        seen.add(index)
        families.add(fid if flags & 0x2000 else None)
    if len(families) != 1:
        raise ValueError("UF2 芯片标记不一致")
    fid = families.pop()
    result = dict(family_id=fid, family=UF2.get(fid, ""), block_count=len(seen))
    if result["family"] == "RP2350":
        result["arch"] = "RISC-V Hazard3" if fid == 0xE48BFF5A else "ARM Cortex-M33"
    if fid == 0x1B57745F:
        result["note"] = "此标记仅证明 nRF52 系列，nRF52840 具体型号待核对。"
    return result


def _elf(blob):
    if (len(blob) < 16 or blob[:4] != b"\x7fELF" or blob[4] not in (1, 2)
            or blob[5] not in (1, 2) or len(blob) < (52 if blob[4] == 1 else 64)):
        raise ValueError("ELF 文件头无效或不完整")
    endian = "<" if blob[5] == 1 else ">"
    bits = 32 if blob[4] == 1 else 64
    machine = struct.unpack_from(endian+"H", blob, 18)[0]
    entry = struct.unpack_from(endian+("I" if bits == 32 else "Q"), blob, 24)[0]
    segments = struct.unpack_from(endian+"H", blob, 44 if bits == 32 else 56)[0]
    arch = {40: "ARM Cortex-M", 243: "RISC-V", 94: "Xtensa", 83: "AVR"}.get(machine, "")
    if segments:
        offset = struct.unpack_from(endian+("I" if bits == 32 else "Q"), blob, 28 if bits == 32 else 32)[0]
        stride = struct.unpack_from(endian+"H", blob, 42 if bits == 32 else 54)[0]
        if (offset < (52 if bits == 32 else 64) or stride < (32 if bits == 32 else 56)
                or offset + segments * stride > len(blob)):
            raise ValueError("ELF 程序头表越界")
    return dict(bits=bits, endian="little" if endian == "<" else "big", e_machine=machine,
                arch=arch, e_entry=entry, segment_count=segments, note="ELF 仅提供架构线索，不能确定具体芯片。")


def _hex(blob):
    high = size = 0
    base = None
    eof = False
    for line, raw in enumerate(io.BytesIO(blob), 1):
        raw = raw.removesuffix(b"\n").removesuffix(b"\r")
        if eof or len(raw) > 521 or not re.fullmatch(rb":(?:[a-fA-F0-9]{2}){5,260}", raw):
            raise ValueError(f"第 {line} 行 HEX 格式错误")
        data = bytes.fromhex(raw[1:].decode("ascii"))
        if sum(data) & 255:
            raise ValueError(f"第 {line} 行 Intel HEX 校验和错误")
        length, offset, kind = struct.unpack_from(">BHB", data)
        if (len(data) != length+5 or kind > 5 or
                (kind and (offset or length != (0, 0, 2, 4, 2, 4)[kind]))):
            raise ValueError(f"第 {line} 行 HEX 记录错误")
        if kind == 0 and length:
            address = high + offset
            if address + length > 1 << 32:
                raise ValueError(f"第 {line} 行地址溢出")
            base = min(base, address) if base is not None else address
            size += length
        elif kind == 1:
            eof = True
        elif kind in (2, 4):
            high = int.from_bytes(data[4:6], "big") << (16 if kind == 4 else 4)
    if not eof or not size:
        raise ValueError("HEX 缺少结束记录或数据")
    hint = ""
    if 0x08000000 <= base <= 0x08FFFFFF:
        hint = "STM32 / CH32 / GD32 (ARM/RISC-V 常见 Flash 基址)"
    elif base == 0:
        hint = "AVR / 8051 / CH32V003 (低址启动)"
    return dict(base_address=base, payload_bytes=size, note=hint, confidence="heuristic")


def _bin(blob):
    if len(blob) >= 36 and blob[0] == 0xE9:
        chip = int.from_bytes(blob[12:14], "little")
        return dict(chip_id=chip, family=ESP.get(chip, ""), min_rev=blob[14],
                    flash_mode={0: "QIO", 1: "QOUT", 2: "DIO", 3: "DOUT"}.get(blob[2], "未知"),
                    flash_size_mb=1 << (blob[3] >> 4), note="仅读取 ESP 镜像头，未校验完整镜像。")
    if not blob:
        raise ValueError("BIN 为空")
    if len(blob) >= 8:
        sp, reset = struct.unpack_from("<II", blob)
        if 0x20000000 <= sp <= 0x20200000 and reset >> 24 in (8, 16) and reset & 1:
            return dict(arch="ARM Cortex-M", stack_pointer=sp, reset_handler=reset,
                        confidence="heuristic", note="裸 BIN 无自描述头，向量表推断仅作参考。")
    return dict(confidence="unknown", note="裸 BIN 无法确认目标芯片。")


def _manifest(blob, root):
    spec = json.loads(blob, object_pairs_hook=esp_station.unique)
    target = spec["extra_esptool_args"]["chip"]
    settings = spec["flash_settings"]
    mapping = spec["flash_files"]
    if not isinstance(mapping, dict) or not 1 <= len(mapping) <= 128 or not isinstance(target, str):
        raise ValueError("清单格式错误")
    if not isinstance(settings, dict):
        raise ValueError("清单参数无效")
    files = {}
    family = _family(target)
    conflict = False
    root = root.resolve()
    remaining = LIMIT
    for address, name in mapping.items():
        if (not re.fullmatch(r"(?:0[xX][a-fA-F0-9]+|[0-9]+)", address) or not isinstance(name, str)
                or not name or PureWindowsPath(name).anchor or ":" in name
                or any(p.rstrip(" ") in ("", ".", "..") or p.endswith((" ", "."))
                       for p in re.split(r"[\\/]", name) if p != ".")):
            raise ValueError("清单地址或相对路径无效")
        path = root
        for part in PureWindowsPath(name).parts:
            path = path / part
            if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
                raise ValueError("清单不允许链接路径")
        if not path.resolve().is_relative_to(root):
            raise ValueError("清单文件超出所在目录")
        entry = files[address] = dict(file_name=name, exists=path.is_file())
        if entry["exists"]:
            data = _read(path, remaining)
            remaining -= len(data)
            entry.update(size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
            if path.suffix.lower() == ".bin" and len(data) >= 36 and data[0] == 0xE9:
                entry["family"] = _bin(data)["family"]
                if family and entry["family"] and entry["family"] != family:
                    conflict = True
    return dict(family=family, chip=target, flash_files=files, image_conflict=conflict,
                flash_settings={k: settings.get(k) for k in ("flash_size", "flash_mode", "flash_freq")},
                complete=all(f.get("size_bytes") for f in files.values()))



def _guide(family):
    method, wiring, command = "查阅原厂下载说明", "先核对原理图和接口电平", ""
    steps = ["核对板版、芯片完整型号、固件来源和目标地址", "按板卡说明确认供电并备份原程序"]
    if family.startswith("ESP32"):
        method, wiring, command = "本地 esptool", "按板卡说明连接 USB 或 UART，核对下载模式", "esptool version"
        steps.append("在烧录站识别实物，再选择完整清单核对分区和容量，确认前复查写入范围")
    elif family.startswith("RP2"):
        method, wiring, command = "BOOTSEL 拖入 UF2", "USB 数据线", "picotool info"
        steps.append("按板卡说明进入 BOOTSEL，核对 INFO_UF2.TXT 和目标型号，仅复制配套 UF2")
    elif family.startswith("STM32"):
        method, wiring, command = "ST-Link / SWD", "SWDIO、SWCLK、GND、3V3 参考电压", "STM32_Programmer_CLI -l"
        steps.append("用 STM32CubeProgrammer 核对器件 ID、地址和擦除范围")
    elif family == "CH32V":
        method, wiring, command = "WCH-LinkE", "按型号核对 SWDIO、GND、3V3 参考电压及是否需要时钟线", "wlink --help"
        steps.append("按官方说明核对调试器模式及芯片型号")
    return dict(method=method, wiring=wiring, steps=steps, sample_command=command)


def _compare(report, board):
    family = report["family"]
    if not report["format_valid"] or not report.get("complete", True):
        return "unknown", "文件格式错误或清单不完整，禁止直接烧录。"
    if report.get("image_conflict"):
        return "unknown", "清单声明与所列 BIN 镜像头冲突，禁止直接烧录。"
    if not board:
        return "unknown", "当前板 BOM 未能唯一确定主控，需人工核对。"
    if not family:
        arch = report["arch"].split(" ")[0]
        if arch and arch not in board["arch"] and report["confidence"] != "heuristic":
            return "mismatch", f"禁止直接烧录，固件架构 {arch} 与 {board['model']} 的 {board['arch']} 不符。"
        return "unknown", "缺少明确芯片标记，不能仅凭架构、地址或向量表判定匹配。"
    target = board["family"]
    if target == "STM32" and family.startswith("STM32"):
        if family != target and family not in board["model"].upper():
            if not re.search(r"STM32[A-Z]\d", board["model"].upper()):
                return "unknown", "需核对 STM32 子系列。"
        else:
            return "match", f"芯片家族一致（{family}），仍需核对板版和容量。"
    elif family == target or (family == "nRF52840" and target == "nRF52"):
        return "match", f"芯片家族一致（{target}），仍需核对板版和容量。"
    return "mismatch", (f"禁止直接烧录，固件目标为 {family}（{report['arch']}），"
                        f"当前板 BOM 主控为 {board['model']}（{board['arch']}）。")


def inspect_firmware_file(path, bom_rows=None):
    path = Path(path)
    fmt = "flasher_args.json" if path.name.lower() == "flasher_args.json" else path.suffix.lower()[1:]
    parsers = {"bin": _bin, "elf": _elf, "hex": _hex, "uf2": _uf2,
               "flasher_args.json": lambda b: _manifest(b, path.parent)}
    if fmt not in parsers:
        raise ValueError("不支持的固件类型")
    blob = _read(path)
    board = detect_board_mcu(bom_rows)
    report = dict(file_name=path.name, size_bytes=len(blob), sha256=hashlib.sha256(blob).hexdigest(),
                  format=fmt, format_valid=True, family="", board_mcu=board, evidence="离线静态解析，未验证实物")
    try:
        report.update(parsers[fmt](blob))
    except (ValueError, KeyError, TypeError, AttributeError, OSError, RecursionError, struct.error) as exc:
        message = str(exc) if type(exc) is ValueError and fmt != "flasher_args.json" else "格式错误或清单文件不可安全读取"
        report.update(format_valid=False, error=message)
    report.setdefault("arch", ARCH.get(report["family"], ""))
    report.setdefault("confidence", "declared" if report["family"] else "unknown")
    status, reason = _compare(report, board)
    report.update(compat_status=status, compat_reason=reason,
                  flash_guide=_guide("" if status == "mismatch" else report["family"] or (board or {}).get("family", "")))
    return report


def detect_uf2_drives(roots=None):
    windows = roots is None
    if windows:
        if os.name != "nt":
            return []
        kernel = ctypes.windll.kernel32
        roots = [f"{chr(letter)}:\\" for letter in range(65, 91)
                 if kernel.GetDriveTypeW(f"{chr(letter)}:\\") == 2]
    drives = []
    for root in roots:
        path = Path(root) / "INFO_UF2.TXT"
        try:
            if path.is_symlink() or not path.is_file():
                continue
            info = _read(path, 16384).decode("utf-8-sig")
            fields = {}
            for line in info.splitlines():
                key, _, value = line.partition(":")
                fields[key.strip().lower()] = value.strip()
            if not (fields.get("model") or fields.get("board-id")):
                continue
            label = Path(root).name
            if windows:
                buf = ctypes.create_unicode_buffer(261)
                kernel.GetVolumeInformationW(root, buf, len(buf), None, None, None, None, 0)
                label = buf.value
            drives.append(dict(drive=str(root), label=label, model=fields.get("model", ""),
                               board_id=fields.get("board-id", "")))
        except (ValueError, OSError):
            continue
    return drives


def _install_dirs():
    # 只允许系统安装区和用户工具安装区，禁止 which 自动补查工作目录。
    roots = []
    for key, sub in (("ProgramFiles", ""), ("ProgramFiles(x86)", ""), ("LOCALAPPDATA", "Programs"),
                     ("APPDATA", "Python"), ("USERPROFILE", ".cargo/bin"), ("USERPROFILE", ".local/bin")):
        if os.environ.get(key):
            base = Path(os.environ[key]) / sub
            if base.is_absolute():
                roots.append(base.resolve())
    excluded = (Path.cwd().resolve(), Path(__file__).resolve().parents[2])
    for value in os.get_exec_path():
        folder = Path(value)
        if not folder.is_absolute() or value.startswith("\\\\"):
            continue
        try:
            folder = folder.resolve()
            if (any(folder.is_relative_to(r) for r in roots)
                    and not any(folder.is_relative_to(r) for r in excluded)):
                yield folder
        except OSError:
            continue


def detect_flash_toolchains():
    directories = list(_install_dirs())
    results = []
    for name, family in (("esptool", "ESP32"), ("STM32_Programmer_CLI", "STM32"),
                         ("openocd", "STM32"), ("pyocd", "STM32"), ("st-flash", "STM32"),
                         ("wlink", "CH32V"), ("picotool", "RP2040/RP2350")):
        found = None
        try:
            if name == "esptool":
                found = Path(esp_station.executable()).resolve()
                if found.is_relative_to(Path.cwd().resolve()) or found.is_relative_to(Path(__file__).resolve().parents[2]):
                    found = None
            else:
                for folder in directories:
                    candidate = folder / (name + ".exe" if os.name == "nt" else name)
                    if candidate.is_symlink():
                        continue
                    found = shutil.which(str(candidate))
                    if found:
                        break
        except (KeyError, ValueError, OSError):
            pass
        results.append(dict(id=name, name=name, family=family, available=bool(found),
                            path_hint=PureWindowsPath(found).name if found else "",
                            guide="仅检测到工具文件，未执行或验证设备。" if found else f"请核对 {name} 官方安装目录及 PATH。"))
    return results

