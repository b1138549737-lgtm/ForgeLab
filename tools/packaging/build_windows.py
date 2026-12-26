"""Build and verify ForgeLab on Windows with an already available PyInstaller."""
import argparse
from hashlib import sha256
import importlib.metadata
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import subprocess
import sys
import sysconfig
import uuid
import zipfile

if __package__:
    from .mcp_smoke import smoke as smoke_mcp
else:
    from mcp_smoke import smoke as smoke_mcp

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / ".forgelab-build"
DIST = ROOT / "dist"
EVIDENCE_FILES = (
    "examples/eda/interface.json",
    "examples/eda/simulated/A.capture.json",
    "examples/eda/simulated/A.net",
    "examples/eda/simulated/B.capture.json",
    "examples/eda/simulated/B.net",
)
DEMO_DIRS = {"Diagram-A", "Diagram-B", "Package-A", "Package-B",
             "Package-SameNameMismatch", "Package-MissingEvidence"}
DEMO_FILES = {"capture.json", "diagram.json", "export.net", "provenance.json",
              "BuildManifest.json", "portable-evidence.json", "SIMULATED-NOT-FIRMWARE.txt", "README.txt"}


def win_path(path, expected=None):
    """Validate project output/input paths without following a link."""
    path = Path(path).absolute()
    for node in (*reversed(path.parents), path):
        try:
            info = node.lstat()
        except FileNotFoundError:
            if expected is not None:
                raise
            continue
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise ValueError("reparse point in build path: " + node.name)
        if node == path and expected and not expected(info.st_mode):
            raise ValueError("unexpected file type: " + node.name)
    return path


def dist_text(version, demo):
    extra = "内置公开练习材料只有模拟文本，不是可烧录固件。\n" if demo else ""
    quickstart = ""
    if tuple(map(int, version.split("."))) >= (0, 1, 7):
        quickstart = (
            "\n新手四步：\n"
            "1. 在首页粘贴项目链接或试用 STM32 桌宠。也可从更多工具进入「项目向导」粘贴公开网址，按回车或点「读取项目」。没有网址可粘贴作者说明；已下载用「本地资料」。\n"
            "2. 下载后点「清点解压目录」。选择项目文件夹并确认关联，按步骤核对清单。选型变化需重新核对。\n"
            "3. 点「AI 分析本项目」。无密钥可复制给网页 AI 并贴回完整回复，或在「AI 设置」填写本次使用的密钥。\n"
            "4. 对陌生项目，核查五步的原文和未采纳项。资料不足时通过「问作者」可复制问题，不会自动发送。\n"
            "若使用「软件内 AI（自填密钥）」，核对本次发送内容和目标后才确认；服务商可能计费。\n\n"
        )
    return (f"ForgeLab {version}｜Windows x64 本地验证版\n\n"
            "请解压整份文件夹再双击 ForgeLab.exe。_internal 与 exe 必须一起保留。\n"
            "运行不需要安装 Python、EDA 或 ESP-IDF。不要从不可信位置运行本程序。\n"
            + quickstart +
            "ForgeLab-MCP.exe 供 AI 客户端通过标准输入输出启动；不监听端口。\n" + extra +
            "未包含私人资料、真实构建产物或 API 密钥。没有签名；这是本地交付，不是已公开发布。\n")


def add_notices(product):
    notices = product / "THIRD-PARTY"
    notices.mkdir()
    base = Path(sys.base_prefix)
    for src, name in ((base / "LICENSE.txt", "Python-LICENSE.txt"),
                      (base / "tcl/tk8.6/license.terms", "Tk-license.terms"),
                      (base / "tcl/tcl8.6/license.terms", "Tcl-license.terms")):
        if src.is_file():
            shutil.copyfile(win_path(src, stat.S_ISREG), notices / name)
    for lib in ("openpyxl", "et_xmlfile", "defusedxml"):
        dep=importlib.metadata.distribution(lib)
        for item in dep.files:
            if item.name.lower().startswith(("license","licence")):
                shutil.copyfile(win_path(dep.locate_file(item), stat.S_ISREG), notices / (lib+"-"+item.name))
    pyi = importlib.metadata.distribution("pyinstaller")
    key = next(p for p in pyi.files if p.name == "COPYING.txt" and ".dist-info" in str(p))
    shutil.copyfile(win_path(pyi.locate_file(key), stat.S_ISREG), notices / "PyInstaller-COPYING.txt")
    (notices / "README.txt").write_text(
        "This local package uses CPython and Tcl/Tk; see the runtime notices in the Python license and Tk license.\n"
        "The executable launcher is provided by PyInstaller; its license includes a bundling exception.\n"
        "Confirm every runtime redistribution obligation, including Microsoft runtime files, before public distribution.\n"
        "No ESP-IDF binaries, third-party reproduction projects, or user data are included.\n",
        encoding="utf-8")


def public_demo(run, env):
    generator = ROOT / "examples/public/make_demo.py"
    if not generator.is_file():
        return None
    win_path(generator, stat.S_ISREG)
    dest = run / "public-demo"
    subprocess.run([sys.executable, "-B", "-m", "examples.public.make_demo", str(dest), "--verify"],
                   cwd=ROOT, env=env, check=True, timeout=35)
    win_path(dest, stat.S_ISDIR)
    # Explicit output whitelist; no .bin files or arbitrary subtrees enter the bundle.
    for path in dest.iterdir():
        if path.name == "SIMULATED-DEMO.txt":
            win_path(path, stat.S_ISREG)
            continue
        if path.name not in DEMO_DIRS:
            raise ValueError("unexpected public demo output: " + path.name)
        for file in win_path(path, stat.S_ISDIR).iterdir():
            if file.name not in DEMO_FILES:
                raise ValueError("unexpected public demo file: " + file.name)
            win_path(file, stat.S_ISREG)
    return dest


def arch(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--staging-only", action="store_true", help="Build and smoke within the fresh build job only")
    args = ap.parse_args(argv)
    if os.name != "nt" or struct.calcsize("P") != 8 or sysconfig.get_platform() != "win-amd64":
        ap.error("Start this script with 64-bit x86 Windows Python.")
    pyi = importlib.metadata.version("pyinstaller")
    ver = (ROOT / "VERSION").read_text(encoding="ascii").strip()
    if not re.fullmatch(r"\d+\.\d+\.\d+", ver):
        ap.error("VERSION must be a numeric major.minor.patch.")
    archive_name = f"ForgeLab-{ver}-Windows-x64.zip"
    folder_name = f"ForgeLab-{ver}"
    final = DIST / folder_name
    for directory in (ROOT, WORK, DIST):
        win_path(directory)
    summary = DIST / f"{folder_name}-smoke.txt"
    if not args.staging_only:
        for output in (final, DIST / archive_name, summary):
            win_path(output)
            if output.exists():
                raise FileExistsError("release output already exists; deliberately do not overwrite it")
    run = WORK / ("windows-" + uuid.uuid4().hex[:12])
    run.mkdir(parents=True, exist_ok=False)
    for area in ("tmp", "spec", "work", "dist", "empty-cwd"):
        (run / area).mkdir()
    build_env = dict(os.environ)
    for variable in tuple(build_env):
        if re.search(r"key|token|secret|password|credential", variable, re.I) or variable.upper() in {
                "PYTHONHOME", "PYTHONSTARTUP", "PYTHONPATH", "TCL_LIBRARY", "TK_LIBRARY", "TCLLIBPATH"}:
            build_env.pop(variable, None)
    build_env.update(TMP=str(run / "tmp"), TEMP=str(run / "tmp"), PYTHONUTF8="1",
                     PYTHONDONTWRITEBYTECODE="1", PYINSTALLER_CONFIG_DIR=str(run / "cache"))
    demo = public_demo(run, build_env)
    if demo is None:
        raise RuntimeError("Public text-only demo is required for the portable bundle.")
    release_tuple = tuple(map(int, ver.split("."))) + (0,)
    pe_version = run / "version-info.txt"
    pe_version.write_text(
        f"VSVersionInfo(ffi=FixedFileInfo(filevers={release_tuple}, prodvers={release_tuple}, "
        "mask=0x3f, flags=0, OS=0x40004, fileType=1, subtype=0, date=(0,0)), "
        "kids=[StringFileInfo([StringTable('040904b0',[StringStruct('FileDescription', "
        f"'ForgeLab workbench'), StringStruct('FileVersion','{ver}'), StringStruct('ProductName','ForgeLab'), "
        f"StringStruct('ProductVersion','{ver}')])]), VarFileInfo([VarStruct('Translation', [1033,1200])])])",
        encoding="ascii")
    spec = run / "spec" / "ForgeLab.spec"
    roots = [str(ROOT)]
    version_file = str(pe_version)
    datas = [(str(win_path(ROOT / rel, stat.S_ISREG)), Path(rel).parent.as_posix())
             for rel in EVIDENCE_FILES]
    datas.append((str(ROOT/"src/ui/workshop.html"),"src/ui"))
    datas.append((str(demo), "examples/public/demo"))
    sources = [str(win_path(ROOT / "tools/packaging" / file, stat.S_ISREG))
               for file in ("entry.py", "mcp_entry.py")]
    # Use distinct PYZ archives for the two entry points but one runtime folder.
    # The console bootloader preserves MCP pipe handles when the GUI one does not.
    spec.write_text(
        "from PyInstaller.utils.hooks import copy_metadata,collect_data_files\n"
        "extra=copy_metadata('pydantic-ai-slim',recursive=True)+collect_data_files('pydantic_ai')\n"
        f"g=Analysis({sources[:1]!r}, pathex={roots!r}, excludes=['numpy','pandas','lxml','PIL','matplotlib','scipy','IPython','pytest'], datas={datas!r}+extra)\n"
        f"m=Analysis({sources[1:]!r}, pathex={roots!r}, excludes=['numpy','pandas','lxml','PIL','matplotlib','scipy','IPython','pytest'])\n"
        f"gui=EXE(PYZ(g.pure), g.scripts, [], exclude_binaries=True, name='ForgeLab', "
        f"console=False, upx=False, version={version_file!r})\n"
        f"mcp=EXE(PYZ(m.pure), m.scripts, [], exclude_binaries=True, name='ForgeLab-MCP', "
        f"console=True, upx=False, version={version_file!r})\n"
        "bundle=COLLECT(gui, mcp, g.binaries, g.datas, m.binaries, m.datas, "
        "strip=False, upx=False, name='ForgeLab')\n", encoding="utf-8")
    command = [sys.executable, "-B", "-m", "PyInstaller", "--noconfirm",
               "--distpath", str(run / "dist"), "--workpath", str(run / "work"), str(spec)]
    print("Build directory:", run, flush=True)
    with (run / "build.log").open("w", encoding="utf-8") as log:
        log.write(f"Windows x64; CPython {sys.version.split()[0]}; PyInstaller {pyi}; ForgeLab {ver}\n")
        log.flush()
        subprocess.run(command, cwd=ROOT, env=build_env, stdout=log, stderr=subprocess.STDOUT,
                       check=True, timeout=420)
    product = run / "dist" / "ForgeLab"
    (product / "README-请先读.txt").write_text(dist_text(ver, bool(demo)), encoding="utf-8-sig")
    add_notices(product)
    smoke_log = run / "smoke.log"
    sroot = Path(os.environ["SystemRoot"])
    # New empty cwd, no Python/IDF on PATH, no user credentials in the smoke process.
    smoke_env = {"SystemRoot": str(sroot), "WINDIR": str(sroot), "PATH": str(sroot / "System32"),
                 "TEMP": str(run / "tmp"), "TMP": str(run / "tmp")}
    exe = product / "ForgeLab.exe"
    subprocess.run([str(exe), "--smoke-log", str(smoke_log)], cwd=run / "empty-cwd", env=smoke_env,
                   check=True, timeout=45, creationflags=subprocess.CREATE_NO_WINDOW)
    text = smoke_log.read_text(encoding="utf-8")
    mcp_exe = product / "ForgeLab-MCP.exe"
    mcp_proof = smoke_mcp(mcp_exe, run / "empty-cwd", smoke_env, expected_version=ver)
    (run / "mcp-smoke.log").write_text(mcp_proof, encoding="utf-8")
    expected_smoke = ["smoke PASS","Studio desktop pet PASS"]
    if release_tuple >= (0, 1, 1, 0):
        expected_smoke.extend(["URL pane=offline snapshot/render/reset",
                               "URL backend=offline pasted public links"])
    if release_tuple >= (0, 1, 2, 0):
        expected_smoke.extend(["URL multi-source=offline independent projects, disk and video clues",
                               "URL AI preview=offline redaction, no request",
                               "multi-source=offline/no URL/editable draft"])
    if release_tuple >= (0, 1, 3, 0):
        expected_smoke.extend(["public URL backend=offline fixture, single page and sanitized excerpt",
                               "public excerpt=editable/redacted/reset"])
    if release_tuple >= (0, 1, 4, 0):
        expected_smoke.append("public gzip=offline fixture, bounded decoder")
    if release_tuple >= (0, 1, 5, 0):
        expected_smoke.extend(["guide core=offline BOM/tutorial separated, source and version retained, flash gated",
                               "five-step=BOM action/fallback/no flash",
                               "guide noun-first=offline negation respected"])
    if release_tuple >= (0, 1, 6, 0):
        expected_smoke.extend(["AI workflow core=offline source clues/redacted evidence/mock review/unknown ID rejected",
                               "actionable-links=attachment/tutorial", "in-app AI=staged/validated/visible",
                               "public absence=raw unavailable candidate excluded"])
    if release_tuple >= (0, 1, 7, 0):
        expected_smoke.extend(["startup=studio/link/five stages/coach/black screen/AI draft/project URL/no URL jobs", "navigation=visible AI/back/advanced",
                               "AI paths=web/in-app/MCP", "progressive=one action/details on demand",
                               "AI client config=frozen sibling stdio path, no config writes"])
    if any(marker not in text for marker in expected_smoke) or any((run / "empty-cwd").iterdir()):
        raise RuntimeError(f"packaged smoke did not prove all expected workflows: {smoke_log}")
    print(text.rstrip())
    print(mcp_proof.rstrip())
    if args.staging_only:
        print("Staged executable:", exe)
        print("Staged MCP executable:", mcp_exe)
        print("Smoke log:", smoke_log)
        return 0
    DIST.mkdir(exist_ok=True)
    package_zip = run / archive_name
    with zipfile.ZipFile(package_zip, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for file in sorted(product.rglob("*")):
            if file.is_file():
                archive.write(file, (Path(folder_name) / file.relative_to(product)).as_posix())
    package_digest = sha256(package_zip.read_bytes()).hexdigest()
    product.rename(final)
    package_zip.rename(DIST / archive_name)
    with summary.open("x", encoding="utf-8") as report:
        report.write(f"ForgeLab {ver} · Windows x64 · CPython {sys.version.split()[0]} · PyInstaller {pyi}\n")
        report.write("Portable smoke: ran packaged executable from separate, empty working directory.\n")
        report.write("Child PATH was limited to Windows System32; no Python/EDA/IDF activated.\n")
        report.write(text)
        report.write(mcp_proof)
        report.write(f"ZIP SHA-256: {package_digest}\n")
    print("Executable:", final / "ForgeLab.exe")
    print("MCP executable:", final / "ForgeLab-MCP.exe")
    print("ZIP:", DIST / archive_name, f"({package_digest})")
    print("Smoke log:", summary)
    return 0


if __name__ == "__main__":
    sys.exit(arch())
