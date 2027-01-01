import argparse
import json
import multiprocessing
import os
import subprocess
import sys


def runner(data):
    return subprocess.run([sys.executable], input=data, stdout=subprocess.PIPE,
                          check=True, timeout=30).stdout


if __name__ == "__main__":
    multiprocessing.freeze_support()
    os.environ["PYDANTIC_AI_NO_BANNER"] = "1"
    os.environ["PYDANTIC_AI_NO_VERSION_CHECK"] = "1"
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--mcp-stdio", action="store_true")
    mode.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    from src.mcp_server import main
    if args.self_test:
        from src.mcp_server.server import self_test
        print(json.dumps(self_test(runner)))
    else:
        main()
