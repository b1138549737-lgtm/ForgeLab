"""Build-time file checks and independent Windows portable/installer acceptance."""
import argparse
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile


def check_names(names):
    seen = set()
    for name in names:
        key = name.replace("\\", "/").removesuffix("/").casefold()
        parts = key.split("/")
        if (key in seen or ":" in key or PureWindowsPath(key).drive
                or any(p in {"", ".", "..", ".agents", ".git", "_local_imports", ".env", "handover.md"}
                       or p.startswith(".env.") or p.endswith((" ", ".", ".db", ".dat"))
                       or ".sqlite" in p or os.path.isreserved(p) for p in parts)
                or ("dist" in parts and not (parts[:3] == ["_internal", "frontend", "dist"]
                                             and parts.count("dist") == 1))):
            raise ValueError(f"禁止打包或路径重复 {name}")
        seen.add(key)


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def tree(path):
    return {p.relative_to(path).as_posix(): digest(p) for p in path.rglob("*") if p.is_file()}


def licenses(third):
    import importlib.metadata as md

    third.mkdir()
    shutil.copyfile("LICENSE", third / "ForgeLab-LICENSE.txt")
    shutil.copyfile("THIRD_PARTY_NOTICES.md", third / "THIRD_PARTY_NOTICES.md")
    shutil.copyfile(Path(sys.base_prefix) / "LICENSE.txt", third / "Python-LICENSE.txt")

    def include(src, folder):
        if src.is_file() and re.match(r"^(licen[cs]e|copying|notice)([._-].*)?$", src.name, re.I):
            folder.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, folder / src.name)

    for dist in md.distributions():
        name = dist.metadata["Name"]
        if name.lower() in {"pip", "playwright", "greenlet", "pyinstaller-hooks-contrib", "pefile", "altgraph"}:
            continue
        for item in dist.files or ():
            if ".." not in item.parts and not item.is_absolute():
                include(Path(dist.locate_file(item)), third / "python" / (name + "-" + dist.version) / Path(item).parent)
    lock = json.loads(Path("frontend/package-lock.json").read_text(encoding="utf8"))
    for key, info in lock["packages"].items():
        if info.get("dev") or not key.startswith("node_modules/") or ".." in Path(key).parts:
            continue
        folder = Path("frontend") / key
        if folder.is_dir():
            for path in folder.iterdir():
                include(path, third / "npm" / key[13:].replace("/node_modules/", "/"))


def package(folder, archive):
    bundle = Path(folder)
    source = tree(Path("frontend/dist"))
    if not source or source != tree(bundle / "_internal/frontend/dist"):
        raise ValueError("前端 SHA-256 或文件集合不一致")
    licenses(bundle / "ThirdParty")
    (bundle / "README-快速上手.txt").write_text(
        "请将整个 ZIP 解压到单独的文件夹，保留 _internal 目录。双击 ForgeLab-Next.exe 启动。需要 Windows x64 和 Edge WebView2。\n"
        "接入 MCP 时，在工作台复制 MCP 配置，或在客户端选择 stdio，将 command 设为同目录 ForgeLab-MCP.exe 的绝对路径，args 设为 []。无需安装 Python。\n"
        "移动文件夹后请更新客户端路径。可在终端运行 ForgeLab-MCP.exe --self-test 自检。\n", encoding="utf8")
    files = sorted(p.relative_to(bundle).as_posix() for p in bundle.rglob("*") if p.is_file())
    check_names(files)
    with zipfile.ZipFile(archive, "w") as z:
        for name in files:
            entry = zipfile.ZipInfo(name, (2024, 1, 1, 0, 0, 0))
            z.writestr(entry, (bundle / name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def verify(args, checks):
    release = args.release_dir.resolve()
    require(re.fullmatch(r"v\d+\.\d+\.\d+(?:-[a-zA-Z0-9-]+)?", args.release_tag), "发布标签无效")
    prefix = "ForgeLab-Next-" + args.release_tag
    archive = release / (prefix + "-Windows-x64.zip")
    setup = release / (prefix + "-Setup.exe")
    checks["sha256_check"] = False
    sums = (release / "SHA256SUMS.txt").read_text(encoding="utf8").splitlines()
    require(sorted(sums) == sorted(f"{digest(p)}  {p.name}" for p in (archive, setup)), "SHA256SUMS 不匹配")
    checks["sha256_check"] = True
    checks["zip_hygiene"] = False
    base = Path(tempfile.gettempdir()).resolve()
    require(not base.is_relative_to(Path(__file__).resolve().parents[2]), "TEMP 必须位于仓库外")
    with tempfile.TemporaryDirectory(prefix="fl-", dir=base) as tmp:
        home = Path(tmp)
        app = home / "portable"
        with zipfile.ZipFile(archive) as z:
            check_names(z.namelist())
            z.extractall(app)
        checks["zip_hygiene"] = True
        local = home / "local"
        local.mkdir()
        db = local / "isolated.db"
        env = dict(os.environ, LOCALAPPDATA=str(local), FORGELAB_NEXT_DB=str(db),
                   TEMP=tmp, TMP=tmp, APPDATA=str(local), WEBVIEW2_USER_DATA_FOLDER=str(home / "wv"))
        for key in ("PYTHONPATH", "PYTHONHOME", "VIRTUAL_ENV"):
            env.pop(key, None)

        def run(exe, *options, timeout=60):
            proc = subprocess.run([exe, *options], cwd=app, env=env, capture_output=True, timeout=timeout)
            require(proc.returncode == 0, f"{exe.name} {options[0]} exit={proc.returncode} "
                    + proc.stderr.decode("utf8", "replace")[-600:])
            return proc.stdout

        checks["portable_smoke"] = False
        gui = app / "ForgeLab-Next.exe"
        report = home / "smoke.json"
        run(gui, "--smoke-file", report)
        smoke = json.loads(report.read_bytes())
        require(smoke["health"]["ok"] is True and Path(smoke["health"]["db_path"]) == db
                and smoke["frontend_ready"] is True and smoke["mcp_exe_ready"] is True, "便携冒烟失败")
        checks["portable_smoke"] = True
        checks["portable_mcp"] = False
        mcp = json.loads(run(app / "ForgeLab-MCP.exe", "--self-test"))
        require(mcp["ok"] is True and mcp["tool_count"] == 6 and mcp["T2"] == "SIGNAL_CONFLICT"
                and mcp["conflict"] == "FPC1", "MCP 契约不匹配")
        checks["portable_mcp"] = mcp
        checks["portable_webview"] = "skipped" if args.skip_webview else False
        if not args.skip_webview:
            report = home / "view.json"
            try:
                run(gui, "--verify-webview", "--smoke-file", report, timeout=35)
            finally:
                if report.is_file():
                    checks["portable_webview"] = json.loads(report.read_bytes())
            view = checks["portable_webview"]
            require(view and view["ok"] is True and view["root_children"] > 0 and view["title"], "React 未挂载")
        checks["installer_checks"] = False
        for option in ("--verify", "--verify-lifecycle"):
            run(setup, option, timeout=180)
        checks["installer_checks"] = True


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--release-dir", type=Path, required=True)
    parser.add_argument("--release-tag", required=True)
    parser.add_argument("--skip-webview", action="store_true")
    args = parser.parse_args()
    checks = {}
    try:
        verify(args, checks)
    except Exception as exc:
        print(json.dumps(dict(ok=False, checks=checks, error=str(exc)), ensure_ascii=False))
        return 1
    print(json.dumps(dict(ok=True, checks=checks), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
