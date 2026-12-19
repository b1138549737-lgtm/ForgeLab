"""Build a newcomer checklist from directory names and metadata, without using file contents."""
import os
from pathlib import Path, PurePosixPath
import re
import stat

MAX_ENTRIES = 5000
MAX_DEPTH = 18
MAX_EVIDENCE = 8
REPARSE = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
FIRMWARE = {".hex", ".bin", ".uf2", ".dfu"}
SOURCE_PROJ = {".uvproj", ".uvprojx", ".ioc", ".ewp"}
PRIMARY_PROJECT = {".eprj3", ".epro", ".kicad_pro", ".prjpcb"}
BOARD_DESIGN = PRIMARY_PROJECT | {".esch2", ".epcb2", ".schdoc", ".pcbdoc",
                                  ".kicad_sch", ".kicad_pcb", ".sch", ".brd"}
MODELS = {".step", ".stp", ".stl", ".obj", ".3mf"}
EXECUTABLE = {".exe", ".msi", ".inf", ".sys", ".apk", ".cmd", ".bat", ".ps1", ".sh"}


def _linked(metadata):
    return stat.S_ISLNK(metadata.st_mode) or bool(getattr(metadata, "st_file_attributes", 0) & REPARSE)


def _enumerate(root):
    seen = links = skipped = unreadable = deep = 0
    capped = False
    # Reject an alias anywhere in the selected root path as well as its children.
    root = root.absolute()
    if ".." in root.parts or root.drive.startswith(chr(92) * 2):
        raise ValueError("请选择一个普通的本地目录。")
    for parent in reversed(root.parents):
        if _linked(parent.lstat()):
            raise ValueError("所选路径经过链接或联接点。")
    names, stack = [], [(root, 0)]
    home = root.lstat()
    if not stat.S_ISDIR(home.st_mode) or _linked(home):
        raise ValueError("请选择一个普通目录，不使用链接或联接点。")
    canonical = root.resolve(strict=True)
    while stack and not capped:
        base, depth = stack.pop()
        try:
            info = base.lstat()
            if _linked(info) or info.st_dev != home.st_dev or not base.resolve(strict=True).is_relative_to(canonical):
                links += 1
                continue
            with os.scandir(base) as entries:
                for ent in entries:
                    if seen >= MAX_ENTRIES:
                        capped = True
                        break
                    seen += 1
                    try:
                        # DirEntry.stat() on Windows does not populate st_dev.
                        m = Path(ent.path).lstat()
                        if _linked(m) or m.st_dev != home.st_dev:
                            links += 1
                        elif stat.S_ISDIR(m.st_mode):
                            if ent.name.casefold() in {".git", "__pycache__"}:
                                skipped += 1
                            elif depth >= MAX_DEPTH:
                                deep += 1
                            else:
                                stack.append((Path(ent.path), depth + 1))
                        elif stat.S_ISREG(m.st_mode):
                            names.append(Path(ent.path).relative_to(root).as_posix())
                    except OSError:
                        unreadable += 1
        except (OSError, ValueError, RuntimeError):
            unreadable += 1
    warnings = []
    if links:
        warnings.append(f"跳过 {links} 个链接、联接点或跨卷项，未跟随。")
    if capped:
        warnings.append(f"达到 {MAX_ENTRIES} 项读取上限，只展示部分材料。")
    if deep:
        warnings.append(f"跳过 {deep} 个超过 {MAX_DEPTH} 层的子目录。")
    if unreadable:
        warnings.append(f"{unreadable} 项无法读取；未发现的材料仍需核实。")
    if skipped:
        warnings.append("跳过版本控制元数据和 Python 缓存目录。")
    return sorted(names, key=lambda s: (s.count("/"), s.casefold(), s)), warnings, bool(
        capped or deep or unreadable or links or skipped
    )


def _has(name, fragments):
    return any(word in name.casefold() for word in fragments)


def _ext(name):
    return Path(name).suffix.casefold()


def _data_tables(names, words):
    return [p for p in names if _has(p, words) and _ext(p) in {
        ".pdf", ".csv", ".tsv", ".xlsx", ".xls", ".ods", ".md", ".txt"
    }]


def _item(title, evidence, status="found", note="", incomplete=False):
    if not evidence:
        status = "attention" if incomplete else "missing"
    if len(evidence) > MAX_EVIDENCE:
        note += f" （共 {len(evidence)} 项，展示前 {MAX_EVIDENCE} 项。）"
    return dict(title=title, status=status, evidence=evidence[:MAX_EVIDENCE], note=note)


def _pet_version(paths):
    if (any("桌宠代码/" in p and _ext(p) in SOURCE_PROJ for p in paths)
            and any("语音固件/" in p and "ci-03t" in p.casefold() for p in paths)
            and any("语音固件/" in p and "su-03t" in p.casefold() for p in paths)
            and any(re.search(r"(?<!\d)[vV]?1\.2\.1(?!\d)", p) for p in paths)):
        return "1.2.1"
    return None


def _pet(paths, partial):
    code = [p for p in paths if p.startswith("桌宠代码/")]
    voice = [p for p in paths if p.startswith("语音固件/")]
    tools = [p for p in paths if p.startswith("烧录工具/")]
    hexes = [p for p in code if _ext(p) == ".hex"]
    # Prefer the explicit release folder, never choose a chip variant or an Objects build output.
    released = [p for p in hexes if _has(p, ("桌宠代码hex文件", "适配国产芯片的hex固件"))]
    builds = [p for p in hexes if p not in released]
    ci = [p for p in voice if "ci-03t" in p.casefold() and _ext(p) == ".bin"]
    ci_ota = [p for p in voice if "ci-03t" in p.casefold() and _ext(p) == ".ota"]
    su = [p for p in voice if "su-03t" in p.casefold() and _ext(p) == ".bin" and
          not _has(Path(p).stem, ("update",))]
    su_up = [p for p in voice if "su-03t" in p.casefold() and _ext(p) == ".bin" and
             _has(Path(p).stem, ("update",))]
    design = [p for p in paths if _ext(p) in BOARD_DESIGN]
    bundled = [p for p in paths if _ext(p) in EXECUTABLE or p.casefold().endswith(".apk.1")]
    items = [
        _item("主控固件 · Project.hex", released, "candidate",
              f"发布目录候选 {len(released)} 份；另见源码目录 HEX {len(builds)} 份，不把中间产物作为发布包，也不替你在普通版和国产芯片版之间选择。", partial),
        _item("主控源码 · Keil 工程", [p for p in code if _ext(p) in SOURCE_PROJ], "found",
              "有 Keil 工程入口；源码和已发布 HEX 是两类材料。只有决定重编时才需要核实编译环境。", partial),
        _item("语音固件 · CI-03T", ci, "candidate",
              "目录标注 CI-03T 的 BIN 候选不等于适配实物，不能与主控 HEX 或 SU-03T1 互换。", partial),
        _item("语音固件 · CI-03T OTA", ci_ota, "attention",
              "单列 .ota 更新文件；不能从后缀推断更新方式或模块适配。", partial),
        _item("语音固件 · SU-03T1", su, "candidate",
              "目录标注 SU-03T1 的发布 BIN；烧录工具目录内示例 BIN 不计为桌宠发布件。", partial),
        _item("语音固件 · SU-03T1 update", su_up, "attention",
              "单列文件名带 update 的 BIN；不与完整发布件或 CI-03T OTA 混用。", partial),
        _item("物料清单", _data_tables(paths, ("物料清单", "bom")), "found",
              "采购参考资料；不等于本机已有原理图/PCB 源文件。", partial),
        _item("结构外壳", [p for p in paths if p.startswith("桌宠模型/") and _ext(p) in MODELS],
              "found", "模型可能有尺寸变体；这里只识别文件，不声明与板型适配。", partial),
        _item("本地原理图 / PCB 原工程", design, "candidate",
              "本地目录未见原工程时，可能由作者另在网上发布；物料清单不替代原工程。", partial),
        _item("随包工具和驱动", bundled, "attention",
              f"只识别文件名；其中烧录工具目录下 {sum(p in tools for p in bundled)} 项。程序、脚本和驱动从未运行或安装。", partial),
    ]
    return items, "先确认要复刻的硬件版本：没买板就核对作者 V1.2.1 图纸和物料清单；已有板就对照丝印核对板号、主控型号和语音模块标签。现在不要选固件。"


def _generic(paths, partial):
    design = [p for p in paths if _ext(p) in BOARD_DESIGN]
    sources = [p for p in paths if _ext(p) in SOURCE_PROJ or p.casefold().endswith("/platformio.ini")
               or Path(p).name.casefold() in {"cmakelists.txt", "platformio.ini", "sdkconfig.defaults"}]
    binaries = [p for p in paths if _ext(p) in FIRMWARE]
    updates = [p for p in paths if _ext(p) == ".ota" or (_ext(p) in FIRMWARE
               and _has(Path(p).stem, ("update", "_ota", "升级")))]
    bins = [p for p in binaries if p not in updates]
    docs = [p for p in paths if _ext(p) in {".md", ".txt", ".pdf", ".docx"}
            and _has(Path(p).name, ("readme", "指南", "说明", "发布", "release", "常见问题"))]
    manifests = [p for p in paths if Path(p).name.casefold() in {"buildmanifest.json", "portable-evidence.json"}]
    tools = [p for p in paths if _ext(p) in EXECUTABLE or p.casefold().endswith(".apk.1")]
    rows = [
        _item("原理图 / PCB 原工程", design, "candidate", "依据扩展名识别，未打开验证工程。", partial),
        _item("源码入口", sources, "candidate", "构建文件不代表已经知道目标板或本机环境。", partial),
        _item("固件候选", bins, "candidate", "仅按名称和扩展名判断，未确认板型、芯片或适配。", partial),
        _item("升级 / OTA 候选", updates, "attention", "不能凭名称与普通发布包互换。", partial),
        _item("发布与构建记录", manifests, "candidate", "发现文件名，不代表已核对内容。", partial),
        _item("物料清单", _data_tables(paths, ("bom", "物料")), "candidate", "仅识别材料名称。", partial),
        _item("外壳或 3D 模型", [p for p in paths if _ext(p) in MODELS], note="未确认大小或适配。", incomplete=partial),
        _item("说明材料", docs, note="可从作者说明核实板版和推荐文件。", incomplete=partial),
        _item("随包程序 / 驱动", tools, "attention", "清点不运行，也不安装。", partial),
    ]
    if bins and not manifests and not design:
        action = "查作者的板卡版号和发布说明，索取配套图纸及构建记录；不要靠固件名选包。"
    elif sources and not binaries and not updates:
        action = "先读项目说明确认目标板和编译工具；确认要重编后再检查本机环境。"
    elif design and bins and manifests:
        action = "先确认手头板卡版号，再手动选定对应图纸与发布包进行核对。"
    else:
        action = "先查作者的板卡版本与发布说明，补齐缺少的材料后再选固件。"
    return rows, action


def _project_candidates(paths):
    """Recognize entries by names, not by guessing that all files form one board."""
    primaries = [PurePosixPath(p) for p in paths if _ext(p) in PRIMARY_PROJECT]
    secondary = [PurePosixPath(p) for p in paths if _ext(p) in BOARD_DESIGN - PRIMARY_PROJECT]
    # Strong project entries shadow supporting objects in the same folder.
    # Only observed/typical EDA subfolder names count, not arbitrary version folders.
    children = {"sch", "pcb", "schematic", "schematics", "layout"}
    selected = [p.as_posix() for p in primaries]
    support = {
        ".eprj3": {".esch2", ".epcb2"},
        ".epro": {".esch2", ".epcb2"},
        ".kicad_pro": {".kicad_sch", ".kicad_pcb"},
        ".prjpcb": {".schdoc", ".pcbdoc"},
    }
    primary_folders = {}
    for p in primaries:
        primary_folders.setdefault(p.parent, set()).update(support[p.suffix.casefold()])

    def is_support(path):
        ext = path.suffix.casefold()
        if ext in primary_folders.get(path.parent, set()):
            return True
        return any(ext in primary_folders[parent] and
                   path.relative_to(parent).parts[0].casefold() in children
                   for parent in path.parents if parent in primary_folders)

    standalone = {p for p in secondary if not is_support(p)}
    # Exact same-basename KiCad drawing/board pair is a single plausible entry;
    # this labels the entry only, not genuine pairing or electrical compatibility.
    for path in secondary:
        if path in standalone and not (path.suffix.casefold() == ".kicad_pcb" and
                                       path.with_suffix(".kicad_sch") in standalone):
            selected.append(path.as_posix())
    return sorted(selected, key=lambda p: (p.count("/"), p.casefold(), p))


def _within_project(paths, entry, candidates):
    chosen = PurePosixPath(entry)
    siblings = [PurePosixPath(p) for p in candidates if p != entry]
    if siblings and (not chosen.parent.parts or any(p.parent == chosen.parent for p in siblings)):
        return [entry], "多个工程共享同一资料目录，未将公用说明、固件或其他文件自动归给选中工程。"
    excludes = {p.parent for p in siblings if chosen.parent in p.parent.parents}
    scoped = [p for p in paths if chosen.parent in PurePosixPath(p).parents
              and excludes.isdisjoint(PurePosixPath(p).parents)]
    if siblings or chosen.parent.parts:
        return scoped, "仅列选中工程所在子目录的材料，排除其他工程和上级公共材料；同目录不证明配套。"
    return scoped, None


def scan(root, selected_project=None):
    """Read names and metadata. A chosen project must exactly match a listed relative path."""
    selected = Path(root)
    try:
        paths, warnings, partial = _enumerate(selected)
    except (OSError, ValueError, RuntimeError):
        return dict(root_name=selected.name, items=[], projects=[], selected_project=None, requires_selection=False,
                    next_action="请选择存在且可读取的普通资料目录（非链接或联接点）。",
                    warnings=["未读取任何材料。"])
    projects = _project_candidates(paths)
    choice = selected_project if isinstance(selected_project, str) and selected_project in projects else None
    invalid = selected_project is not None and choice is None
    needs_choice = bool(projects) and choice is None and (len(projects) > 1 or invalid)
    if invalid:
        warnings.append("没有使用上次选择：它不是本次所列的相对工程入口。")
    if needs_choice:
        rows = [_item("工程选择", projects, "candidate",
                      "只列项目入口；选定之前不会将任一工程的图纸、固件和配套说明拼在一起。",
                      partial)]
        action = "请按作者说明或手头板号选择一个工程入口；现在不要选固件。"
    elif choice or projects:
        scoped, note = _within_project(paths, choice or projects[0], projects)
        if note:
            warnings.append(note)
        rows, action = _generic(scoped, partial)
    elif _pet_version(paths):
        rows, action = _pet(paths, partial)
    else:
        rows, action = _generic(paths, partial)
    warnings.insert(0, f"清点了 {len(paths)} 个普通文件。只凭文件名和目录分类，不解析、不运行、不做兼容性判断。")
    return dict(root_name=selected.name, items=rows, next_action=action, warnings=warnings,
                projects=projects, selected_project=choice, requires_selection=needs_choice)
