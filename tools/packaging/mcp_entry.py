"""Console-subsystem entry for portable ForgeLab's local MCP server."""
import argparse
import sys


def start(argv=None):
    parser = argparse.ArgumentParser(description="ForgeLab MCP over inherited standard input/output")
    parser.add_argument("--mcp-stdio", action="store_true", help="Run the stdio server (the default)")
    parser.parse_args(argv)
    if sys.stdin is None or sys.stdout is None:
        return 2
    from src.mcp_server import main
    return main()


if __name__ == "__main__":
    raise SystemExit(start())
