import multiprocessing
import os

if __name__ == "__main__":
    multiprocessing.freeze_support()
    os.environ["PYDANTIC_AI_NO_BANNER"] = "1"
    os.environ["PYDANTIC_AI_NO_VERSION_CHECK"] = "1"
    from src.api.launcher import main
    raise SystemExit(main())
