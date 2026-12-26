"""Windows desktop entry. No implicit model requests or workspace imports."""
import os
from pathlib import Path
import sys


def main():
    for version in range(46, 57):
        os.environ[f"FL{version}"] = "1"
    os.environ.update(FORGELAB_OFFICIAL_ONLY="1", PYDANTIC_AI_NO_BANNER="1",
                      PYDANTIC_AI_NO_VERSION_CHECK="1")
    root = Path(os.environ["LOCALAPPDATA"]) / "ForgeLab"
    root.mkdir(exist_ok=True)
    os.chdir(root)
    if "--classic" in sys.argv:
        from src.ui.preview import main as classic
        sys.argv = sys.argv[:1]
        classic()
        return
    from src.ui.workshop import launch
    launch()


if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    main()
