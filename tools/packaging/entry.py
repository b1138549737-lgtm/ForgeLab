"""Frozen entry point. An explicit smoke mode logs to a newly created file."""
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import sys
import traceback

from src.ui.preview import main as workbench


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-log":
        path = Path(sys.argv[2])
        # Only write where the developer explicitly asked; never replace a previous log.
        with path.open("x", encoding="utf-8") as out:
            with redirect_stdout(out), redirect_stderr(out):
                sys.argv[:] = [sys.argv[0], "--smoke"]
                try:
                    workbench()
                except BaseException:
                    traceback.print_exc()
                    return 1
        return 0
    workbench()
    return 0


if __name__ == "__main__":
    sys.exit(main())
