import json
import sys

from .server import main, self_test

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        try:
            print(json.dumps(self_test()))
        except Exception:
            print(json.dumps(dict(ok=False, error="MCP self-test failed")))
            raise SystemExit(1)
        raise SystemExit(0)
    main()
