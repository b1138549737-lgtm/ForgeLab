"""Read-only F04: verify one recorded EDA capture and one firmware release."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat

from ..eda.diagram import _analyze
from ..package.manifest import inspect as inspect_release

REPO = Path(__file__).resolve().parents[2]
SIGNALS = ("SDA", "SCL")
JSON_LIMIT = 1 << 20
APP_LIMIT = 32 << 20
PROJECT_SUFFIXES = {".eprj3", ".esch2", ".ecfg", ".evar", ".epcb2", ".epan2"}
READ_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, RuntimeError)
GUI_VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:\.[a-fA-F0-9]+)?")


class EvidenceError(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise EvidenceError(reason)


def digest(data):
    return sha256(data).hexdigest()


def relative_ref(ref):
    require(isinstance(ref, str) and bool(ref) and not re.search(r"[:\\\x00-\x1f]", ref),
            "引用不是受支持的相对文件路径")
    parts = ref.split("/")
    require(all(part and part not in {".", ".."} and not part.endswith((".", " ")) for part in parts),
            "引用路径越出所选资料或不明确")
    return Path(*parts)


def checked_path(path, expected, *, allow_missing_leaf=False):
    path = Path(path)
    require(".." not in path.parts, "不接受含上级跳转的路径")
    require(not path.drive or bool(path.root), "不接受驱动器相对路径")
    path = path.absolute()
    require(not path.drive.startswith("\\"), "仅支持本地资料目录")
    for part in (*reversed(path.parents), path):
        try:
            info = part.lstat()
        except FileNotFoundError:
            if allow_missing_leaf and part == path:
                return None
            raise
        require(not stat.S_ISLNK(info.st_mode) and not (getattr(info, "st_file_attributes", 0) & 0x400),
                "不读取符号链接、联接点或其他重解析点")
    require(expected(info.st_mode), "所选位置的文件类型不对")
    return path


def reason(exc, fallback):
    return str(exc) if isinstance(exc, EvidenceError) else fallback


def decode_object(raw):
    def unique(pairs):
        record = {}
        for key, value in pairs:
            require(key not in record, "JSON 含重复字段")
            record[key] = value
        return record
    record = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique)
    require(isinstance(record, dict), "JSON 记录类型不对")
    return record


class Snapshot:
    """Only content we actually used is included; absolute paths never enter the report."""
    def __init__(self):
        self.values = []

    def read(self, path, limit):
        self.values.append(["path", str(path.absolute())])
        try:
            safe = checked_path(path, stat.S_ISREG)
            with safe.open("rb") as stream:
                data = stream.read(limit + 1)
            require(len(data) <= limit, "证据文件超过离线读取上限")
        except READ_ERRORS:
            self.values.append(["unavailable"])
            raise
        self.values.append(["sha256", digest(data)])
        return data

    def object(self, path):
        return decode_object(self.read(path, JSON_LIMIT))

    def revision(self):
        return digest(json.dumps(self.values, separators=(",", ":")).encode())


def _project_snapshot(directory, snap):
    expected = {}
    todo = [directory]
    visited = 0
    while todo:
        folder = checked_path(todo.pop(), stat.S_ISDIR)
        members = []
        with os.scandir(folder) as entries:
            for entry in entries:
                visited += 1
                require(visited <= 128, "工程文件数超过此样例校验上限")
                members.append(Path(entry.path))
        for member in sorted(members):
            m = member.lstat()
            require(not stat.S_ISLNK(m.st_mode) and not (getattr(m, "st_file_attributes", 0) & 0x400),
                    "工程样例内存在符号链接或重解析点")
            if stat.S_ISDIR(m.st_mode):
                todo.append(member)
            elif member.suffix.lower() in PROJECT_SUFFIXES:
                expected[member.relative_to(directory).as_posix()] = digest(snap.read(member, JSON_LIMIT))
    return expected


def _load_diagram(directory, snap):
    try:
        directory = checked_path(directory, stat.S_ISDIR)
        cap = snap.object(directory / "capture.json")
        provenance = snap.object(directory / "provenance.json")
        record = snap.object(directory / "diagram.json")
        raw = snap.read(directory / relative_ref(cap["netlist_path"]), JSON_LIMIT)
        require(cap["netlist_path"] == "export.net" and cap["format"] == "Protel2"
                and type(cap["schema_version"]) is int and cap["schema_version"] == 1
                and type(record["schema_version"]) is int and record["schema_version"] == 1,
                "不是受支持的 Protel2 捕获或记录版本")
        kind = cap["evidence_kind"]
        require(kind in {"real", "simulated"} and record["evidence_kind"] == kind,
                "图纸捕获与结果证据标签不一致")
        sheet = cap["sheet_id"]
        require(isinstance(sheet, str) and re.fullmatch(r"[a-fA-F0-9]{16,32}", sheet)
                and cap["expected_sheet_id"] == provenance["export_page"] == record["sheet_id"] == sheet
                and cap["sync_ok"] is provenance["sync_ok"] is True,
                "缺少已同步的活动原理图页凭证")
        version = cap["eda_version"]
        require(kind != "real" or (type(version) is str and GUI_VERSION.fullmatch(version)
                and provenance["version"] == record["eda_version"] == version),
                "捕获的 EDA 版本不一致")
        require(type(provenance["raw_size"]) is int and len(raw) == provenance["raw_size"] > 0
                and digest(raw) == provenance["raw_sha256"] == record["netlist"]["sha256"],
                "原始网表的内容或大小与捕获凭证不一致")
        mapping = snap.read(REPO / "examples/eda/interface.json", JSON_LIMIT)
        require(digest(mapping) == provenance["interface_sha256"], "器件映射与捕获时不一致")
        if kind == "real":
            tab = provenance["tab"]
            require(isinstance(tab, str) and re.fullmatch(re.escape(sheet) + r"@[a-fA-F0-9]{64}", tab)
                    and isinstance(provenance["session"], str) and bool(provenance["session"].strip())
                    and str(provenance["session_status"]).lower() in
                    {"alive", "open", "opened", "ready", "active", "running", "connected"},
                    "缺少有效 EDA 会话和活动页标签")
            if "session_reported_path" in provenance:
                cli_path = provenance["session_reported_path"]
                if cli_path:
                    require(isinstance(cli_path, str) and
                            cli_path.replace("\\", "/").casefold().endswith("/" + cap["project_relpath"].casefold()),
                            "CLI 会话没有指向捕获工程")
                else:
                    require(provenance.get("verified_gui_project_uuid") == tab.split("@")[1],
                            "GUI 工程标识与捕获活动页不一致")
            rev = cap["board_rev"]
            require(rev in ("A", "B"), "当前只核对 ForgeLab 的 A/B 原理图样例")
            path = f"examples/eda/native/ForgeLab-{rev}/ForgeLab-{rev}.eprj3"
            require(cap["project_relpath"] == path, "原工程引用不在 ForgeLab 样例范围内")
            project = REPO / relative_ref(path)
            original = snap.object(project)
            require([key for key, page in original["profile"]["sheets"].items()
                     if isinstance(page, dict) and page.get("title") == "Bus"] == [sheet],
                    "Bus 活动页已变化或不唯一")
            files = _project_snapshot(project.parent, snap)
            require(files == provenance["snapshot_files"] and
                    digest(json.dumps(files, sort_keys=True).encode()) == cap["project_snapshot_ref"],
                    "原工程内容已变化，须重新捕获，不能使用旧结论")
        fresh = _analyze(raw, cap, decode_object(mapping), verified_capture=(kind == "real"))
        require(fresh["netlist"]["export_status"] == ("captured" if kind == "real" else "simulation"),
                "原始网表不能完整解析")
        require(json.dumps(record, sort_keys=True) == json.dumps(fresh, sort_keys=True),
                "已保存的图纸结论与原始网表重新推导的结果不一致")
        return kind, fresh, None
    except READ_ERRORS as exc:
        return "unknown", {}, reason(exc, "图纸捕获证据缺失、损坏或不能读取")


def _package(directory, snap):
    out = {"file_check": {"status": "UNKNOWN"}, "build_evidence_check": {"status": "UNKNOWN"},
           "kind": "unknown", "signals": {}, "record_id": None, "artifact_ref": None}
    try:
        directory = checked_path(directory, stat.S_ISDIR)
        m_path = directory / "BuildManifest.json"
        initial_m = snap.read(m_path, JSON_LIMIT)
        manifest = decode_object(initial_m)
    except READ_ERRORS as exc:
        why = reason(exc, "缺少或无法读取发布包的 BuildManifest.json")
        out["file_check"]["reason"] = out["build_evidence_check"]["reason"] = why
        return out
    ref = None
    original_app = None
    safe_app = False
    try:
        art = manifest["artifact"]
        ref = relative_ref(art["relative_path"])
        # A missing regular-file leaf does not invalidate otherwise complete build records.
        path = checked_path(directory / ref, stat.S_ISREG, allow_missing_leaf=True)
        safe_app = path is None
        original_app = snap.read(directory / ref, APP_LIMIT)
        safe_app = True
        expected = art["sha256"]
        require(isinstance(expected, str) and re.fullmatch("[0-9a-f]{64}", expected),
                "清单缺少有效 SHA-256 指纹")
        actual = digest(original_app)
        out["file_check"] = {"status": "MATCH" if actual == expected else "MISMATCH", "expected_sha256": expected,
                             "actual_sha256": actual, "size_bytes": len(original_app),
                             "refs": ["BuildManifest.json#/artifact", ref.as_posix()],
                             "reason": "文件字节与清单指纹一致" if actual == expected else "实际文件指纹与清单不符"}
        out["artifact_ref"] = ref.as_posix()
    except READ_ERRORS as exc:
        out["file_check"]["reason"] = reason(exc, "缺少应用 BIN 或有效指纹声明")
    p_path = directory / "portable-evidence.json"
    try:
        initial_p = snap.read(p_path, JSON_LIMIT)
        portable = decode_object(initial_p)
        require(all(type(m.get("schema_version")) is int and m["schema_version"] == 1
                    for m in (manifest, portable)), "不支持的发布包记录版本")
        lk, rk = manifest.get("evidence_kind"), portable.get("evidence_kind")
        out["kind"] = lk if lk == rk and lk in ("real", "simulated") else "mixed"
        # inspect_release reopens the same files, so call it only after both
        # portable records and the application pass our local no-link preflight.
        require(ref is not None and safe_app, "应用文件引用不可安全读取")
        inspect = inspect_release(directory)
        require(snap.read(m_path, JSON_LIMIT) == initial_m
                and snap.read(p_path, JSON_LIMIT) == initial_p
                and ((checked_path(directory / ref, stat.S_ISREG, allow_missing_leaf=True) is None)
                     if original_app is None else snap.read(directory / ref, APP_LIMIT) == original_app),
                "核对期间发布包发生改变")
        require(inspect["file_check"] == out["file_check"]["status"], "核对期间实际文件发生改变")
        if inspect["build_evidence_check"] == "PORTABLE_CONSISTENT":
            out["build_evidence_check"] = {"status": "PORTABLE_CONSISTENT",
                                           "reason": "便携构建记录内部一致；未认证发布者",
                                           "refs": ["BuildManifest.json#/refs", "portable-evidence.json#/driver_binding",
                                                    "portable-evidence.json#/app_output_record"]}
            out["signals"] = manifest["signals"]
            if isinstance(manifest.get("record_id"), str):
                out["record_id"] = manifest["record_id"]
        else:
            out["build_evidence_check"]["reason"] = "便携构建记录的出处、内容或编译标记不一致"
    except READ_ERRORS as exc:
        why = reason(exc, "缺少或无法读取可移植构建证据 portable-evidence.json")
        if "发生改变" in why:
            out["file_check"] = {"status": "UNKNOWN", "reason": why}
        out["build_evidence_check"]["reason"] = why
    return out


def evaluate_signals(diagram_signals, firmware_signals, enabled=True):
    """Compare only individually known routes. One unknown cannot mask a proved conflict."""
    result = []
    for name in SIGNALS:
        row = diagram_signals.get(name, {})
        diagram = row.get("gpio") if row.get("state") == "known" else None
        firmware = firmware_signals.get(name) if enabled else None
        if not enabled:
            status, why = "NOT_EVALUATED", "未将清单的引脚结论绑定给所选文件"
        elif type(diagram) is not int or type(firmware) is not int:
            status, why = "UNKNOWN", "图纸路径或构建配置证据不足"
            if row.get("state") == "ambiguous":
                why = "原始网表路径不唯一，不能猜测 GPIO"
        elif diagram == firmware:
            status, why = "MATCH", "图纸与生效构建配置的 GPIO 一致"
        else:
            status, why = "MISMATCH", "图纸与生效构建配置的 GPIO 不一致"
        result.append({"signal": name, "status": status, "diagram_gpio": diagram,
                       "firmware_gpio": firmware, "reason": why,
                       "diagram_refs": row.get("refs", [])})
    return result


def _compare(diagram_kind, diagram, package):
    fw_kind = package["kind"]
    kind = fw_kind if fw_kind == diagram_kind and fw_kind in {"real", "simulated"} else "mixed"
    file_status, build_status = package["file_check"]["status"], package["build_evidence_check"]["status"]
    enabled = file_status == "MATCH" and build_status == "PORTABLE_CONSISTENT" and kind != "mixed"
    rows = evaluate_signals({r["signal"]: r for r in diagram.get("signals", [])}, package["signals"], enabled)
    if file_status == "MISMATCH":
        overall = "FILE_MISMATCH"
    elif any(r["status"] == "MISMATCH" for r in rows):
        overall = "SIGNAL_CONFLICT"
    elif all(r["status"] == "MATCH" for r in rows):
        overall = "SCOPED_MATCH"
    else:
        overall = "UNKNOWN"
        # A file may match independently, even when a cross-domain check is impossible.
        if file_status != "MISMATCH" and not enabled:
            for r in rows:
                r.update(status="UNKNOWN", reason="缺少可用于引脚核对的一致证据")
    return overall, kind, rows


def check(diagram_dir, package_dir, candidates=()):
    """Check two explicit directories, optionally vetting explicitly selected alternatives."""
    capture_dir, package_dir = Path(diagram_dir), Path(package_dir)
    snap = Snapshot()
    snap.values.append(["choice", str(capture_dir.absolute()), str(package_dir.absolute())])
    dk, diagram, diagram_issue = _load_diagram(capture_dir, snap)
    fw = _package(package_dir, snap)
    overall, kind, signals = _compare(dk, diagram, fw)
    replacement = None
    verified_candidates = []
    names = {str(package_dir.absolute()).casefold()}
    # Deliberately do not scan sibling directories or infer a candidate from a board label.
    if overall in {"SIGNAL_CONFLICT", "FILE_MISMATCH"} and dk == "real":
        for count, choice in enumerate(candidates):
            if count >= 32:
                verified_candidates = []
                break
            candidate = Path(choice)
            identity = str(candidate.absolute()).casefold()
            if identity in names:
                continue
            names.add(identity)
            snap.values.append(["candidate", identity])
            other = _package(candidate, snap)
            state, origin, _ = _compare(dk, diagram, other)
            if state == "SCOPED_MATCH" and origin == "real":
                verified_candidates.append(candidate.name)
        if len(verified_candidates) == 1 and verified_candidates[0]:
            replacement = verified_candidates[0]
    headline, action = {
        "SCOPED_MATCH": ("已查文件和两条信号一致", "查看本次证据；结论不覆盖供电、烧录或实板。"),
        "SIGNAL_CONFLICT": ("文件与清单一致，但至少一条已查引脚冲突", "按板版向作者确认配套整包，再重新核对。"),
        "FILE_MISMATCH": ("实际文件与清单指纹不符", "找回作者的同一次完整发布包，再重新核对；不要用当前清单推断该文件的引脚。"),
        "UNKNOWN": ("证据不足，尚不能确认配套", "补齐缺少的图纸捕获、实际应用文件或构建证据后再查。"),
    }[overall]
    if overall == "UNKNOWN":
        if fw["file_check"]["status"] == "UNKNOWN":
            action = "向作者索取同次发布的应用 BIN 和 BuildManifest.json，再查文件指纹。"
        elif fw["build_evidence_check"]["status"] == "UNKNOWN":
            action = "请作者补充对应应用的可移植构建记录，再核对引脚。"
        elif diagram_issue:
            action = "重新捕获当前工程的活动原理图页和原始网表，再核对引脚。"
        elif kind == "mixed":
            action = "选择同属真实证据的图纸和发布包，不能把模拟样例当成真实验证。"
        else:
            action = "补齐有歧义信号的器件引脚资料或网表路径，再核对这条线。"
    if replacement:
        action = f"选择已核对的候选整包「{replacement}」，用同一张图纸重新核对。"
    if kind == "simulated":
        headline = "模拟：" + headline
    elif kind == "mixed":
        headline = "证据不完整或混合：" + headline
    missing = [v for v in [diagram_issue,
               fw["file_check"].get("reason") if fw["file_check"]["status"] == "UNKNOWN" else None,
               fw["build_evidence_check"].get("reason") if fw["build_evidence_check"]["status"] == "UNKNOWN" else None]
               if v]
    if diagram and kind != "mixed" and fw["file_check"]["status"] == "MATCH" and fw["signals"]:
        missing.extend(f"{r['signal']}：{r['reason']}" for r in signals if r["status"] == "UNKNOWN")
    revision = snap.revision()
    return {"schema_version": 1, "report_id": revision, "input_revision": revision,
            "evidence_kind": kind, "overall": overall, "headline": headline, "next_action": action,
            "file_check": fw["file_check"], "build_evidence_check": fw["build_evidence_check"],
            "signal_checks": signals, "missing": missing, "replacement": replacement,
            "selected_inputs": {"diagram_id": diagram.get("record_id"), "manifest_id": fw["record_id"],
                                "artifact_ref": fw["artifact_ref"]},
            "scope": "ForgeLab 参考工程，仅应用文件及 SDA/SCL；不验证实板或发布者身份。"}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--diagram", required=True, type=Path, help="capture directory")
    p.add_argument("--package", required=True, type=Path, help="release directory")
    p.add_argument("--candidate", action="append", default=[], type=Path, help="explicit alternate release; repeatable")
    a = p.parse_args()
    print(json.dumps(check(a.diagram, a.package, a.candidate), indent=2, ensure_ascii=True))


if __name__ == "__main__":
    main()
