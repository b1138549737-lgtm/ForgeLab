"""Validate this checkout's trusted local Studio build. Never run on imported files."""
import argparse
import hashlib
import json
import mmap
import os
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import zipfile


class ReleaseError(ValueError):
    pass


def require(ok, reason):
    if not ok:
        raise ReleaseError(reason)


def ordinary(path):
    info = path.lstat()
    require(not (getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)
            and (stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode)),
            "产物含链接或特殊文件")


def inventory(folder):
    for path in folder.iterdir():
        ordinary(path)
        if path.is_dir():
            yield from inventory(path)
        else:
            yield path


def compare_archive(stage, archive):
    files = {p.relative_to(stage).as_posix(): p for p in inventory(stage)}
    for name in ("ForgeLab.exe", "_internal/src/ui/components64.NOTICE",
                 "ThirdParty/frontend107.NOTICE", "_internal/src/ui/frontend107.js",
                 "_internal/src/ui/frontend107.css", "ThirdParty/ForgeLab-LICENSE.txt", "ThirdParty/Python-LICENSE.txt"):
        require(name in files and files[name].stat().st_size, "缺少主程序、许可或声明")
    count = len(files)
    seen = set()
    with zipfile.ZipFile(archive) as package:
        for entry in package.infolist():
            # .NET Framework may use Windows separators.
            name = entry.orig_filename.replace("\\", "/")
            parts = name.removesuffix("/").split("/")
            require(all(x not in ("", ".", "..") and ":" not in x and "\0" not in x
                        and not x.endswith((" ", ".")) for x in parts), "ZIP 路径异常")
            key = "/".join(parts).casefold()
            require(key not in seen and not stat.S_ISLNK(entry.external_attr >> 16),
                    "ZIP 含重复路径或链接")
            seen.add(key)
            if name.endswith("/"):
                require(not entry.file_size and stage.joinpath(*parts).is_dir(), "ZIP 目录不匹配")
                continue
            path = files.pop(name, None)
            require(path and entry.file_size == path.stat().st_size, "ZIP 文件列表或大小不匹配")
            with package.open(entry) as source, path.open("rb") as target:
                while data := source.read(1024 * 1024):
                    require(data == target.read(len(data)), "ZIP 文件内容不匹配")
                require(not target.read(1), "暂存文件已变化")
    require(not files, "ZIP 遗漏暂存文件")
    return count


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inspect110(root, stage):
    """Compare every shipped UI entry and required notice. Reject private file types anywhere."""
    source = root / "src/ui"
    target = stage / "_internal/src/ui"
    ordinary(source)
    assets = {p.name for p in source.iterdir() if p.suffix in {".css", ".js", ".html", ".ico"}}
    assets.add("components64.NOTICE")
    require({"frontend107.js", "frontend107.css", "progress110.js", "workshop.html",
             "project_space.js", "studio64.js", "bootstrap108.js", "home64.html",
             "guide64.html", "components64.js", "chat108.css"}.issubset(assets),
            "桌面源码不完整")
    require({p.name for p in target.iterdir() if p.is_file()} == assets, "桌面资源列表不一致")
    for name in sorted(assets):
        ordinary(source / name)
        require(digest(source / name)==digest(target / name), "桌面资源与源码不一致")
    for src,dest in [("LICENSE","ThirdParty/ForgeLab-LICENSE.txt"),
                     ("src/ui/frontend107.NOTICE","ThirdParty/frontend107.NOTICE"),
                     ("examples/eda/interface.json","_internal/examples/eda/interface.json")]:
        require(digest(root / src)==digest(stage / dest),"声明或接口文件不匹配")
    for name in ("license.occt.txt","license.occt-import-js.txt","occt-import-js.js",
                 "occt-import-js-worker.js","occt-import-js.wasm"):
        cad = target / "cad67" / name
        require(cad.is_file() and cad.stat().st_size>0,"缺少 STEP 运行资源或许可")
        require(digest(cad)==digest(root/".forgelab-build/cad67/node_modules/occt-import-js/dist"/name),
                "STEP 资源与构建输入不一致")
    reserved = {".git",".agents",".codex",".forgelab-build","_local_imports","_local_history",
                "__pycache__","node_modules","window-state-v1",".env","credentials"}
    rejected = {".db",".sqlite",".sqlite3",".flbackup",".key",".pfx",".p12",".log",
                ".txt~",".dmp",".pyc",".pdb",".env",".bak",".7z",".rar"}
    for path in inventory(stage):
        rel = path.relative_to(stage)
        parts={s.casefold() for s in rel.parts}
        name=path.name.casefold()
        require(not parts.intersection(reserved) and path.suffix.casefold() not in rejected
                and not name.startswith((".env.","workspaces-v1.","credentials.","id_rsa","id_ed25519")),
                "发现工作区或非发布文件")
        if path.suffix.casefold()==".zip":
            require(rel.as_posix()=="_internal/base_library.zip","未列入清单的压缩文件")
        if path.suffix.casefold()==".pem":
            require(rel.as_posix()=="_internal/certifi/cacert.pem" and b"PRIVATE KEY" not in path.read_bytes(),
                    "证书文件不符合发布清单")
        if path.suffix.casefold()==".png":
            require(rel.parent.as_posix()=="_internal/src/ui/guide85" and name in {"step0.png","step1.png","step2.png"}
                    and digest(path)==digest(root/".forgelab-build/web64/guide85"/path.name),"图片不符合帮助素材清单")
    return len(assets)


def run_checked(args, **kwargs):
    subprocess.run(args, check=True, timeout=180, stdin=subprocess.DEVNULL,
                   creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0),
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kwargs)


def check_signature(path):
    command = ("$ErrorActionPreference='Stop'; "
               "$sig=Get-AuthenticodeSignature -LiteralPath $env:FORGELAB_SIGNATURE_TARGET; "
               "if ($sig.Status -ne 'Valid' -or !$sig.SignerCertificate) {exit 1}")
    shell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    run_checked([str(shell), "-NoProfile", "-NonInteractive", "-Command", command],
                env=dict(os.environ, FORGELAB_SIGNATURE_TARGET=str(path)))


def publish(target, report):
    data = (json.dumps(report, indent=2, sort_keys=True) + "\n").encode()
    if target.exists():
        ordinary(target)
        require(target.read_bytes() == data, "已有不同清单，请先归档旧产物")
        return
    # Windows rename refuses existing destinations. POSIX rename would overwrite.
    with tempfile.TemporaryDirectory(dir=target.parent) as scratch:
        pending = Path(scratch) / "checksums"
        pending.write_bytes(data)
        if os.name == "nt":
            pending.rename(target)
        else:
            os.link(pending, target)


def verify(root, require_signature=False):
    version = (root / "VERSION").read_text(encoding="utf-8-sig").strip()
    preview = (root / "PREVIEW").read_text(encoding="utf-8-sig").strip()
    require(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", version)
            and re.fullmatch(r"[0-9]+", preview), "版本格式错误")
    folder = root / "dist" / f"Studio{preview}"
    stage = folder / "ForgeLab"
    setup = folder / "ForgeLab-Setup.exe"
    archive = folder / "ForgeLab-Windows-x64.zip"
    app = stage / "ForgeLab.exe"
    for path in (folder.parent, folder, stage, setup, archive):
        ordinary(path)
    paths = (setup, archive, app)
    count = compare_archive(stage, archive)
    modern=int(preview)>=110
    details={}
    if modern:
        details['ui_count']=inspect110(root,stage)
    for name in ("VERSION", "PREVIEW"):
        require((stage / "_internal" / name).read_bytes() == (root / name).read_bytes(),
                "暂存版本与源码不符")
    hashes = {p.name: digest(p) for p in paths}
    # csc /resource stores the complete ZIP verbatim behind a length prefix.
    with setup.open("rb") as exe, archive.open("rb") as source:
        with mmap.mmap(exe.fileno(), 0, access=mmap.ACCESS_READ) as image, \
                mmap.mmap(source.fileno(), 0, access=mmap.ACCESS_READ) as payload:
            offset = image.find(payload)
            require(offset >= 4 and image[offset-4:offset] == len(payload).to_bytes(4, "little"),
                    "安装器内嵌包与 ZIP 不一致")
    if require_signature:
        for path in (setup, app):
            check_signature(path)
    run_checked([str(setup), "--verify"])
    if modern:
        run_checked([str(setup), "--verify-lifecycle"])
        for options in ([],["--classic"]):
            run_checked([str(app), "--verify-desktop", *options])
        details.update(isolated_lifecycle_verified=True,desktop_verified=["shadcn","classic"])
        inspect110(root,stage)
    require(all(digest(p) == hashes[p.name] for p in paths), "验收期间产物发生变化")
    compare_archive(stage, archive)
    publish(folder / "SHA256SUMS.json", {
        "version": version, "preview": preview, "file_count": count,
        "authenticode": "valid" if require_signature else "unchecked",
        "installer_verified": True, "sha256": hashes, **details,
    })


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="只验收本仓库自行构建的可信产物")
    parser.add_argument("--require-signature", action="store_true")
    options = parser.parse_args()
    try:
        verify(Path(__file__).resolve().parents[2], options.require_signature)
    except (OSError, ValueError, subprocess.SubprocessError, zipfile.BadZipFile,
            RuntimeError, EOFError, OverflowError) as exc:
        detail = str(exc) if isinstance(exc, ReleaseError) else type(exc).__name__
        parser.exit(1, f"验收失败（{detail}）\n")
    print("验收通过，清单 SHA256SUMS.json")
