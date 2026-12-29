"""Offline regression. Run each unittest directory separately for Tk isolation."""
import argparse
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--strict", action="store_true", help="Require original native, firmware and capture evidence")
    args = parser.parse_args()
    env = dict(os.environ, PYTHONUTF8="1", FORGELAB_STRICT_FIXTURES=str(int(args.strict)))
    python = [sys.executable, "-B", "-X", "utf8"]
    jobs = [python + ["judge.py"]]
    if args.strict:
        jobs.append(python + ["judge.py", "--real"])
    for folder in sorted((ROOT / "tests").iterdir()):
        if folder.is_dir() and any(folder.glob("test_*.py")):
            jobs.append(python + ["-m", "unittest", "discover", "-v", "-s", "tests/" + folder.name])
    jobs.append(python + ["-m", "unittest", "discover", "-v", "-s", "src/agent_lab", "-t", "."])
    jobs.extend(["node", path.relative_to(ROOT).as_posix()] for path in sorted((ROOT / "tests/ui").glob("*.cjs")))
    failed = []
    for command in jobs:
        print("RUN", *command[1:], flush=True)
        try:
            result = subprocess.run(command, cwd=ROOT, env=env, timeout=300)
            if result.returncode:
                failed.append(command[-1])
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(type(exc).__name__)
            failed.append(command[-1])
    print("Suites:",len(jobs),"failed:",failed,flush=True)
    return int(bool(failed))


if __name__ == "__main__":
    sys.exit(main())
