"""Publisher entry point. Run only against ForgeLab's own controlled example."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

PROJECT = Path(__file__).resolve().parents[2]
EXAMPLE = PROJECT / "examples/firmware"
INPUTS = ("CMakeLists.txt", "main/CMakeLists.txt", "main/Kconfig.projbuild", "main/display.c")


def dump(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def build(rev):
    if rev not in ("A", "B"):
        raise ValueError("expected A or B")
    idf = Path(os.environ["IDF_PATH"]) / "tools/idf.py"
    if not idf.is_file():
        raise RuntimeError("Select an existing, activated ESP-IDF environment first")
    run_id = rev + "-" + uuid.uuid4().hex[:12]
    run = EXAMPLE / "_work" / run_id
    run.mkdir(parents=True, exist_ok=False)
    project = run / "source"
    for name in INPUTS + ("variants/" + rev + ".defaults",):
        out = project / name
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(EXAMPLE / name, out)
    hashes = {p.relative_to(project).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in sorted(project.rglob("*")) if p.is_file()}
    dump(run / "source_snapshot.json", hashes)
    tmp = run / "tmp"
    tmp.mkdir()
    env = dict(os.environ, IDF_TARGET="esp32s3", IDF_COMPONENT_MANAGER="0",
               IDF_CCACHE_ENABLE="0", CCACHE_DISABLE="1", PYTHONDONTWRITEBYTECODE="1",
               PYTHONUTF8="1", TMP=str(tmp), TEMP=str(tmp), GIT_OPTIONAL_LOCKS="0")
    # Use CMake directly so the process count is bounded on laptops.
    base = ["cmake", "-G", "Ninja", "-S", str(project), "-B", str(run / "build"),
            "-DIDF_TARGET=esp32s3", "-DPYTHON=" + sys.executable,
            "-DSDKCONFIG=" + str(run / "sdkconfig"),
            "-DSDKCONFIG_DEFAULTS=" + str(project / "variants" / (rev + ".defaults")),
            "-DCCACHE_ENABLE=0", "-DCMAKE_EXPORT_COMPILE_COMMANDS=ON"]
    compile_cmd = ["cmake", "--build", str(run / "build"), "--target", "app", "--parallel", "4"]
    print("publisher run:", run, flush=True)
    results = []
    with (run / "build.log").open("w", encoding="utf-8") as log:
        for cmd in (base, compile_cmd):
            log.write(json.dumps(cmd) + "\n")
            log.flush()
            code = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT,
                                  cwd=project, env=env, check=False).returncode
            results.append(code)
            dump(run / "status.json", {"build_id": run_id, "board_rev": rev,
                 "evidence_kind": "real", "exit_codes": results, "target": "esp32s3"})
            if code:
                raise RuntimeError(f"build failed ({code}); no release: {run / 'build.log'}")
    from manifest import publish
    output = publish(run, EXAMPLE / "releases")
    print("release:", output)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("usage: python src/package/build_release.py A|B")
    build(sys.argv[1])
