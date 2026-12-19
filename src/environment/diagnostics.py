"""Check local tool metadata only. This module never starts a child process."""
from itertools import islice
import json
import math
import os
from pathlib import Path
from queue import Empty, Queue
import re
import stat
import sys
import threading
import time

TOOL_INFO = {
    "esp-idf": ("ESP-IDF SDK", "https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/windows-setup.html"),
    "python": ("Python", "https://www.python.org/downloads/windows/"),
    "cmake": ("CMake", "https://cmake.org/download/"),
    "ninja": ("Ninja", "https://ninja-build.org/"),
    "keil": ("Keil MDK / μVision", "https://www.keil.arm.com/"),
}
PROFILES = {"esp-idf": ("esp-idf", "python", "cmake", "ninja"), "keil": ("keil",)}
NAMES = {"python": ("python.exe", "python3.exe", "python3", "python"),
         "cmake": ("cmake.exe", "cmake"), "ninja": ("ninja.exe", "ninja"),
         "keil": ("UV4.exe", "UV5.exe", "uVision.exe")}
ROOT = Path(__file__).resolve().parents[2]
KNOWN_IMPORT = ROOT / "_local_imports"
WORKER = threading.Lock()
MAX_META_BYTES = 65536
MAX_PATH_DIRS = 96
SDK_MARKERS = ("tools/idf.py", "tools/cmake/project.cmake", "tools/cmake/version.cmake")
_VERSION = re.compile(r"^\s*set\s*\(\s*IDF_VERSION_(MAJOR|MINOR|PATCH)\s+([0-9]{1,4})\s*\)\s*(?:#.*)?$", re.M)


class UnsafePath(ValueError):
    pass


def _row(tool_id, status, source=None, path=None, version=None, reason=""):
    label, url = TOOL_INFO[tool_id]
    return {"id": tool_id, "label": label, "status": status, "source": source,
            "path": str(path) if path is not None else None, "version": version,
            "reason": reason, "official_url": url}


def _local_syntax(value):
    # Check before lstat: never open a server, device, alternate stream or relative shell path.
    if not isinstance(value, (str, os.PathLike)):
        raise UnsafePath("请填写本机的绝对路径。")
    value = os.fspath(value)
    if not isinstance(value, str) or not value or value.startswith(("\\\\", "//")) or "\x00" in value:
        raise UnsafePath("只接受本机路径，不读取网络共享、设备或特殊路径。")
    p = Path(value)
    if not p.is_absolute() or ".." in p.parts or ":" in str(p)[len(p.drive):]:
        raise UnsafePath("请使用不含上级跳转或文件流的本机绝对路径。")
    if os.name == "nt":
        for name in p.parts[1:]:
            if name.endswith((".", " ")) or re.fullmatch(
                r"(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\..*)?", name, re.I
            ):
                raise UnsafePath("不接受 Windows 路径别名或保留设备名。")
        # Drive-letter mappings to a network share must not pass the UNC syntax check.
        import ctypes
        if ctypes.windll.kernel32.GetDriveTypeW(ctypes.c_wchar_p(p.anchor)) == 4:
            raise UnsafePath("不读取映射的网络盘。")
    return p


def _physical(path):
    for part in (*reversed(path.parents), path):
        info = part.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise UnsafePath("不跟随符号链接、联接点或其他重解析点。")
    return path.resolve(strict=True), info


def _under(path, excluded):
    return any(path == root or root in path.parents for root in excluded)


def _metadata_path(value, expected, excluded):
    p = _local_syntax(value)
    if _under(p, excluded):
        raise UnsafePath("不检查导入资料目录内的可执行文件或工具。")
    resolved, info = _physical(p)
    if _under(resolved, excluded):
        raise UnsafePath("不检查导入资料目录内的可执行文件或工具。")
    if not expected(info.st_mode):
        raise UnsafePath("所选位置的文件或目录类型不对。")
    return resolved

def _read_metadata(path, excluded):
    path = _metadata_path(path, stat.S_ISREG, excluded)
    with path.open("rb") as stream:
        data = stream.read(MAX_META_BYTES + 1)
    if len(data) > MAX_META_BYTES:
        raise ValueError("metadata exceeds limit")
    return data.decode("utf-8-sig")


def _sdk(value, source, excluded):
    out_id = "esp-idf"
    try:
        path = _metadata_path(value, stat.S_ISDIR, excluded)
        for marker in SDK_MARKERS:
            _metadata_path(path / marker, stat.S_ISREG, excluded)
        matches = _VERSION.findall(_read_metadata(path / SDK_MARKERS[-1], excluded))
        if len(matches) == 3 and {name for name, _ in matches} == {"MAJOR", "MINOR", "PATCH"}:
            values = dict(matches)
            version = ".".join(str(int(values[k])) for k in ("MAJOR", "MINOR", "PATCH"))
            return _row(out_id, "READY", source, path, version,
                        "已确认 SDK 文件布局和版本定义；未运行 idf.py 或验证编译器。")
        return _row(out_id, "FOUND_UNVERIFIED", source, path,
                    reason="发现 SDK 文件，但无法从版本定义确认版本；没有执行脚本。")
    except (FileNotFoundError, UnsafePath) as exc:
        return _row(out_id, "INVALID_PATH", source,
                    reason=str(exc) if isinstance(exc, UnsafePath) else "路径不存在或缺少 ESP-IDF 标准文件。")
    except (OSError, ValueError) as exc:
        if isinstance(exc, TimeoutError):
            raise
        return _row(out_id, "ERROR", source, reason="无法完整读取 SDK 元数据。")


def _eim_selection(env, excluded):
    """Try documented-style local metadata locations; never source installer profiles."""
    roots = []
    drive = env.get("SYSTEMDRIVE")
    if isinstance(drive, str) and re.fullmatch(r"[a-zA-Z]:", drive):
        roots.append(Path(drive + "/") / "Espressif" / "tools")
    if env.get("IDF_TOOLS_PATH"):
        roots.append(Path(env["IDF_TOOLS_PATH"]))
        roots.append(Path(env["IDF_TOOLS_PATH"]) / "tools")
    home = env.get("USERPROFILE") or env.get("HOME")
    if home:
        roots.append(Path(home) / ".espressif" / "tools")
    seen = set()
    options = set()
    for root in roots:
        if root in seen:
            continue
        seen.add(root)
        try:
            data = json.loads(_read_metadata(root / "eim_idf.json", excluded))
            records = data.get("idfInstalled")
            if not isinstance(records, list) or len(records) > 32:
                continue
            selected = data.get("idfSelectedId")
            # Do not infer a preferred SDK from version number or list order.
            candidates = [x for x in records if isinstance(x, dict) and
                          isinstance(x.get("path"), str) and (not selected or x.get("id") == selected)]
            for record in candidates:
                options.add(record["path"])
        except (OSError, ValueError, AttributeError) as exc:
            if isinstance(exc, TimeoutError):
                raise
    return sorted(options)


def _for_executable(tool_id, value, source, excluded):
    try:
        p = _metadata_path(value, stat.S_ISREG, excluded)
        if p.name.casefold() not in {name.casefold() for name in NAMES[tool_id]}:
            raise UnsafePath("文件名不是此项支持的可执行入口；未运行。")
        if tool_id == "python" and sys.executable and p == Path(sys.executable):
            version = ".".join(str(part) for part in sys.version_info[:3])
            return _row(tool_id, "READY", source, p, version,
                        "这是 ForgeLab 当前正在运行的 Python；不代表 ESP-IDF Python 依赖完整。")
        return _row(tool_id, "FOUND_UNVERIFIED", source, p,
                    reason="发现文件，未运行来路未核实的程序，也未确认版本或可用性。")
    except (UnsafePath, FileNotFoundError) as exc:
        return _row(tool_id, "INVALID_PATH", source,
                    reason=str(exc) if isinstance(exc, UnsafePath) else "未找到指定的文件。")
    except OSError as exc:
        if isinstance(exc, TimeoutError):
            raise
        return _row(tool_id, "ERROR", source, reason="无法读取工具文件元数据。")


def _probe_tool(tool_id, explicit, env, excluded):
    if tool_id == "esp-idf":
        if explicit is not None:
            return _sdk(explicit, "manual", excluded)
        if env.get("IDF_PATH"):
            return _sdk(env["IDF_PATH"], "IDF_PATH", excluded)
        possibilities = _eim_selection(env, excluded)
        if len(possibilities) == 1:
            return _sdk(possibilities[0], "EIM", excluded)
        if possibilities:
            return _row(tool_id, "FOUND_UNVERIFIED", "EIM",
                        reason="有多个 SDK 候选，不从目录名猜版本；请手动选定实际 SDK。")
        return _row(tool_id, "NOT_FOUND", reason="未在 IDF_PATH 或有限安装记录中发现；可能已安装但未激活。")

    if explicit is not None:
        return _for_executable(tool_id, explicit, "manual", excluded)
    paths = env.get("PATH", "").split(os.pathsep)[:MAX_PATH_DIRS]
    considered = set()
    for entry in paths:
        if not entry:
            continue
        base = Path(entry.strip().strip('"'))
        if not base.is_absolute() or base in considered:
            continue
        considered.add(base)
        for name in NAMES[tool_id]:
            row = _for_executable(tool_id, base / name, "PATH", excluded)
            if row["status"] in {"READY", "FOUND_UNVERIFIED"}:
                return row
    if tool_id == "python" and sys.executable:
        current = _for_executable(tool_id, sys.executable, "runtime", excluded)
        if current["status"] == "READY":
            return current
    if tool_id == "keil":
        drive = env.get("SYSTEMDRIVE")
        if isinstance(drive, str) and re.fullmatch(r"[A-Za-z]:", drive):
            guess = Path(drive + "/") / "Keil_v5" / "UV4" / "UV4.exe"
            row = _for_executable(tool_id, guess, "default_location", excluded)
            if row["status"] == "FOUND_UNVERIFIED":
                return row
    return _row(tool_id, "NOT_FOUND",
                reason="此次没有找到工具；不等于未安装。可以手动定位已安装文件。")


def _excluded_roots(items):
    paths = [KNOWN_IMPORT.absolute()]
    for value in islice(items, 16):
        try:
            p = Path(value)
        except (TypeError, ValueError):
            continue
        if p.is_absolute() and ".." not in p.parts:
            paths.append(p.absolute())
    return tuple(paths)


def _bounded_probes(tools, manual, env, excluded, timeout_s):
    """At most one outstanding daemon worker; a returned timeout cannot start another."""
    if not WORKER.acquire(blocking=False):
        return [_row(k, "TIMEOUT", reason="上一轮本地元数据读取尚未结束；稍后复查。") for k in tools]
    results = Queue(maxsize=len(tools))
    stopped = threading.Event()

    def work():
        try:
            excluded_paths = set(excluded)
            for root in excluded:
                try:
                    excluded_paths.add(_physical(_local_syntax(root))[0])
                except (OSError, ValueError):
                    pass
                if stopped.is_set():
                    return
            for k in tools:
                if stopped.is_set():
                    break
                try:
                    row = _probe_tool(k, manual.get(k), env, excluded_paths)
                except TimeoutError:
                    row = _row(k, "TIMEOUT", reason="本地元数据读取超时；未判断为未安装。")
                except (OSError, TypeError, ValueError):
                    row = _row(k, "ERROR", reason="无法安全读取本地元数据。")
                results.put_nowait(row)
        finally:
            WORKER.release()

    end = time.monotonic() + timeout_s
    try:
        threading.Thread(target=work, daemon=True, name="ForgeLabMetadata").start()
    except RuntimeError:
        WORKER.release()
        return [_row(k, "ERROR", reason="无法启动本地元数据检查。") for k in tools]
    checked = {}
    while len(checked) < len(tools):
        remaining = end - time.monotonic()
        if remaining <= 0:
            break
        try:
            row = results.get(timeout=remaining)
        except Empty:
            break
        checked[row["id"]] = row
    stopped.set()
    return [checked.get(k) or _row(k, "TIMEOUT",
                    reason="达到本轮等待上限；未读完的项目不判为未安装。") for k in tools]


def inspect_environment(intent="package", profile="esp-idf", manual=None, *,
                        environ=None, timeout_s=1.75, untrusted_roots=()):
    """Check selected intent/profile without running an SDK, executable, or shell."""
    if profile == "stm32-keil":
        profile = "keil"
    tools = PROFILES.get(profile, ()) if isinstance(profile, str) else ()
    if intent == "package":
        rows = [_row(k, "NOT_REQUIRED", reason="只做现成发布包核对，不需要编译环境。") for k in tools]
        return {"intent": intent, "profile": profile, "tools": rows,
                "next_action": "继续核对现成发布包；不用安装编译工具。"}
    if intent != "rebuild" or not tools:
        return {"intent": intent, "profile": profile, "tools": [],
                "next_action": "请先选择已支持的复刻意图和开发工具类型；未检测环境。"}
    if not isinstance(timeout_s, (int, float)) or not math.isfinite(timeout_s) or not 0 < timeout_s <= 10:
        raise ValueError("timeout_s must be finite and within (0, 10]")
    explicit = dict(manual or {})
    supplied = os.environ if environ is None else environ
    # A dict snapshot loses os.environ's case-insensitive Windows keys.
    env = {k.upper(): v for k, v in supplied.items() if isinstance(k, str) and isinstance(v, str)}
    rows = _bounded_probes(tools, explicit, env, _excluded_roots(untrusted_roots), float(timeout_s))
    if any(x["status"] == "TIMEOUT" for x in rows):
        action = "有项目未在时限内返回；稍后复查或手动指定其本机路径，不要按未安装处理。"
    elif any(x["status"] in {"NOT_FOUND", "INVALID_PATH", "ERROR"} for x in rows):
        action = "先手动定位标出的工具并复查；确实未安装时再用官方入口。"
    else:
        action = "按项目说明确认实际工具链后再重编；当前结果不是一次构建验证。"
    return {"intent": intent, "profile": profile, "tools": rows, "next_action": action}
