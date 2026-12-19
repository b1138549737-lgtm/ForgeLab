"""Read two real releases; swap one file only in a fresh temporary copy."""
import argparse
import json
from pathlib import Path
import shutil
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "src/package"))
from manifest import inspect, need, parse


def replay(a, b):
    a, b = Path(a), Path(b)
    before_a, before_b = inspect(a), inspect(b)
    ma, mb = parse(a / "BuildManifest.json"), parse(b / "BuildManifest.json")
    for r in (before_a, before_b):
        need((r["file_check"], r["evidence_kind"], r["build_evidence_check"]) ==
             ("MATCH", "real", "PORTABLE_CONSISTENT"), "two complete real packages required")
    need(ma["board_rev"] == "A" and mb["board_rev"] == "B", "expected firmware A then B")
    name = ma["artifact"]["relative_path"]
    need(name == mb["artifact"]["relative_path"] == "forgelab_display.bin", "unexpected application name")
    need(before_a["actual_sha256"] != before_b["actual_sha256"], "expected different application bytes")
    tmp_parent = HERE / "_work"
    tmp_parent.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=tmp_parent) as temp:
        target = Path(temp) / "copy"
        shutil.copytree(b, target)
        shutil.copyfile(a / name, target / name)
        switched = inspect(target)
        need(switched["file_check"] == "MISMATCH", "did not detect same-name swap")
    return {"A": before_a, "B": before_b, "B_copy_with_A_BIN": switched,
            "scope": "Real firmware bytes; controlled fault injection. No schematic or hardware tested."}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("A")
    ap.add_argument("B")
    args = ap.parse_args()
    print(json.dumps(replay(args.A, args.B), indent=2))
