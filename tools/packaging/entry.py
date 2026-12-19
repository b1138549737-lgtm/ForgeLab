"""Frozen entry point. An explicit smoke mode logs to a newly created file."""
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
import sys
import traceback

from src.ui.preview import main as workbench


def _offline_url_smoke():
    # Exercise the actual frozen reader; never contact a site or an API here.
    import src.web_intake as intake

    def denied(*args, **kwargs):
        raise AssertionError("offline paste attempted live network")

    old_fetch = intake.fetch
    intake.fetch = denied
    try:
        link = "https://github.com/forgelab-smoke/public-example"
        result = intake.analyze("https://oshwhub.com/forgelab-smoke/public-example",
                                pasted_text="源码（模拟例）：" + link)
        if result.get("source_status") != "pasted" or not any(
                row.get("url") == link for row in result.get("items", ())):
            raise AssertionError("offline pasted link did not produce a candidate material")
    finally:
        intake.fetch = old_fetch
    print("URL backend=offline pasted public links")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-log":
        path = Path(sys.argv[2])
        # Only write where the developer explicitly asked; never replace a previous log.
        with path.open("x", encoding="utf-8") as out:
            with redirect_stdout(out), redirect_stderr(out):
                sys.argv[:] = [sys.argv[0], "--smoke"]
                try:
                    _offline_url_smoke()
                    workbench()
                except BaseException:
                    traceback.print_exc()
                    return 1
        return 0
    workbench()
    return 0


if __name__ == "__main__":
    sys.exit(main())
