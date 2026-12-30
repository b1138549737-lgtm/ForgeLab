"""Windows desktop entry. No implicit model requests or workspace imports."""
import os
from pathlib import Path
import sys


def main():
    for version in range(46, 57):
        os.environ[f"FL{version}"] = "1"
    os.environ.update(FORGELAB_OFFICIAL_ONLY="1", PYDANTIC_AI_NO_BANNER="1",
                      PYDANTIC_AI_NO_VERSION_CHECK="1")
    if sys.argv[1:]==["--verify-desktop"] or sys.argv[1:]==["--verify-desktop","--classic"]:
        # No user profile, imported project, credentials, or real device in this path.
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["LOCALAPPDATA"]=tmp
            try:
                from src.ui.smoke110 import check_desktop
                check_desktop("--classic" in sys.argv)
            except Exception:
                raise SystemExit(1)
        return
    root = Path(os.environ["LOCALAPPDATA"]) / "ForgeLab"
    root.mkdir(exist_ok=True)
    os.chdir(root)
    from src.ui.workshop import launch
    launch()


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()
