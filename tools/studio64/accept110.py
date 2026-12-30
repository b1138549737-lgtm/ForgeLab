"""Fail-fast frontend acceptance. All project data and provider calls are synthetic."""
import argparse
import hashlib
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
FRONT = ROOT / "tools/frontend107"
UI = ROOT / "src/ui"
CHECKS = (
    ("smoke107",), ("smoke107","--classic"), ("parity108",), ("steps110",),
    ("chat108",), ("motion108",), ("tools109",), ("desktop110",),
    ("stages110",), ("pcb110",), ("maps110",), ("supply110",),
    ("space110",), ("frames110",), ("lamp110",), ("state110",), ("recovery110",),
    ("native107",), ("native107","--classic"),
)


def inspect_sources():
    prohibited = re.compile(r"\b(?:fragment108|control108|actions110|workspace110|renderGuide108|renderHtml|cloneNode)\b")
    html = re.compile(r"\b(?:dangerouslySetInnerHTML|DOMParser|innerHTML|outerHTML|insertAdjacentHTML|createDocumentFragment)\b")
    paths = sorted(FRONT.glob("*.tsx"))
    for path in [*paths, *UI.glob("*.html"), *UI.glob("*.js")]:
        if path.name in ("frontend107.js","components64.js"):
            continue  # Compiled vendor code is not a view.
        text = path.read_text("utf8")
        if prohibited.search(text) or (path.suffix == ".tsx" and html.search(text)):
            raise ValueError("Legacy rendering in " + path.name)
    if (FRONT / "fragment108.tsx").exists() or (FRONT / "actions110.tsx").exists():
        raise ValueError("Legacy view converter still present")
    print("PASS view sources:",len(paths),"TSX files",flush=True)


def checked(command, env, seconds):
    print("RUN", *command[1:],flush=True)
    process = subprocess.run(command, cwd=ROOT, env=env, timeout=seconds, check=False)
    if process.returncode:
        raise RuntimeError("Exit " + str(process.returncode) + " for " + str(command[-1]))


def assets():
    return {p.name:hashlib.sha256(p.read_bytes()).digest() for p in UI.glob("frontend107.*")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild",action="store_true",
                        help="run strict TypeScript and rebuild, fail if previously checked-in output was stale")
    args=parser.parse_args()
    env=dict(os.environ, PYTHONUTF8="1", PYTHONUNBUFFERED="1", FL64="1")
    env.pop("PYTHONOPTIMIZE",None)
    env.pop("FORGELAB_CLASSIC_UI",None)
    started=time.monotonic()
    try:
        inspect_sources()
        before=assets()
        if args.rebuild:
            npm = shutil.which("npm.cmd" if os.name=="nt" else "npm")
            if not npm:
                raise RuntimeError("Missing npm")
            checked([npm,"--prefix","tools/frontend107","run","build"],env,180)
            if before != assets():
                raise RuntimeError("Frontend assets changed on rebuild. Review them, then rerun.")
        for name,*flags in CHECKS:
            checked([sys.executable,"-B","-X","utf8","tools/studio64/"+name+".py",*flags],env,180)
        if before != assets():
            raise RuntimeError("Frontend changed while acceptance was running")
    except (OSError,ValueError,RuntimeError,subprocess.TimeoutExpired) as exc:
        print("FAIL",exc,file=sys.stderr)
        return 1
    print("PASS UI suites:",len(CHECKS), "seconds:",round(time.monotonic()-started))
    return 0


if __name__=="__main__":
    sys.exit(main())
