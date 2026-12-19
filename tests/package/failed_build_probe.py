"""Opt-in real compiler failure; writes only a new project-local fault-injection run."""
from pathlib import Path
import json
import shutil
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src/package"))
import build_release
import manifest


def main():
    source = build_release.EXAMPLE
    history = source / "releases"
    old = next((p for p in sorted(history.glob("A-*")) if (p / "forgelab_display.bin").is_file()), None)
    if old is None:
        raise RuntimeError("build one successful real A release first")
    before = manifest.inspect(old)
    scratch = Path(__file__).parent / ".scratch"
    scratch.mkdir(exist_ok=True)
    test = Path(tempfile.mkdtemp(prefix="neg-", dir=scratch))
    for rel in build_release.INPUTS + ("variants/A.defaults",):
        p = test / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / rel, p)
    (test / "variants/A.defaults").write_text("CONFIG_FORGELAB_SDA=9\nCONFIG_FORGELAB_SCL=9\n")
    previous = test / "releases" / old.name
    shutil.copytree(old, previous)
    # The reference driver has a compile-time constraint against identical signals.
    build_release.EXAMPLE = test
    try:
        build_release.build("A")
    except RuntimeError:
        runs = list((test / "_work").iterdir())
        receipt = manifest.parse(runs[0] / "status.json")
        log = (runs[0] / "build.log").read_bytes()
        if (len(runs) != 1 or receipt["exit_codes"][0] != 0 or receipt["exit_codes"][-1] == 0 or
                b"SDA and SCL must differ" not in log or
                list((test / "releases").iterdir()) != [previous] or
                manifest.inspect(previous) != before):
            raise RuntimeError("failure did not meet the expected fault signature")
        print(json.dumps({"test": "real compiler, deliberately invalid config",
                          "run": runs[0].name, "exit_codes": receipt["exit_codes"],
                          "previous_release_intact": True, "new_release_count": 0}, indent=2))
    else:
        raise RuntimeError("invalid config unexpectedly passed")


if __name__ == "__main__":
    main()
