"""ForgeLab 离线验收。运行 python -B -X utf8 verify_all.py [--json]。"""
import argparse
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent


def firmware_judge():
    import judge
    with judge.inputs(real=False) as paths:
        rows = {k: judge.replay(paths, k) for k in judge.STATES}
        judge.validate(rows, real=False)
    if set(rows) != {"T1", "T2", "T2-recheck", "T3", "T4"}:
        raise ValueError
    return {k: r["overall"] for k, r in rows.items()}


def run_module(module, *args, data=b"", timeout=30):
    return subprocess.run([sys.executable, "-B", "-X", "utf8", "-m", module, *args],
                          cwd=ROOT, capture_output=True, input=data, timeout=timeout, check=True)


def mcp_stdio():
    from src.mcp_server.server import self_test
    return self_test(lambda data: run_module("src.mcp_server", data=data).stdout)


def unit_tests():
    run = run_module("unittest", "tests.api.test_bridge", "tests.api.test_flash_tools",
                     "tests.mcp_server.test_stdio", timeout=180)
    match = re.search(rb"Ran (\d+) tests?", run.stderr)
    if not match or not int(match[1]):
        raise ValueError
    return dict(count=int(match[1]), result=run.stderr.decode("utf8").strip().splitlines()[-1])


class Bundle(HTMLParser):
    def __init__(self):
        super().__init__()
        self.assets = []

    def handle_starttag(self, tag, attrs):
        key = {"link": "href", "script": "src", "img": "src"}.get(tag)
        if key in dict(attrs):
            self.assets.append((tag, dict(attrs)[key]))


def frontend_bundle():
    dist = (ROOT / "frontend/dist").resolve()
    parser = Bundle()
    parser.feed((dist / "index.html").read_text(encoding="utf8"))
    parser.close()
    if not any(tag == "script" for tag, _ in parser.assets):
        raise ValueError
    for _, value in parser.assets:
        url = urlsplit(value)
        path = (dist / url.path).resolve()
        if (url.scheme or url.netloc or value.startswith(("/", "\\")) or not path.is_relative_to(dist)
                or not path.is_file() or not path.stat().st_size):
            raise ValueError
    return dict(assets=len(parser.assets))


def ecosystem_deliverables():
    extension = ROOT / "eda-extension"
    manifest = json.loads((extension / "extension.json").read_text(encoding="utf8"))
    if manifest["name"] != "forgelab-companion" or manifest["version"] != "0.3.0":
        raise ValueError("扩展标识或版本不符")
    menu = manifest["headerMenus"]["pcb"][0]
    handlers = [item["registerFn"] for item in menu["menuItems"]]
    source = (extension / "src/index.ts").read_text(encoding="utf8")
    exports = re.findall(r"export (?:async )?function (\w+)\(", source)
    if menu["title"] != "ForgeLab" or len(set(handlers)) != 3 or not set(handlers) <= set(exports):
        raise ValueError("PCB 菜单与导出方法不一致")
    docs = ["THIRD_PARTY_NOTICES.md", "ACCEPTANCE.md", "README.md", "docs/status.md"]
    for name in docs:
        if not (ROOT / name).read_text(encoding="utf8").strip():
            raise ValueError(name)
    return dict(extension=manifest["name"], version=manifest["version"], menus=len(handlers), documents=docs)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    checks = {}
    for check in (firmware_judge, mcp_stdio, unit_tests, frontend_bundle, ecosystem_deliverables):
        try:
            result = dict(ok=True, details=check())
        except Exception as exc:
            result = dict(ok=False, error=type(exc).__name__)
        checks[check.__name__] = result
        if not args.json:
            print("通过" if result["ok"] else "失败", check.__name__,
                  json.dumps(result.get("details", result.get("error")), ensure_ascii=False))
    ok = all(r["ok"] for r in checks.values())
    if args.json:
        print(json.dumps(dict(ok=ok, checks=checks), ensure_ascii=False))
    else:
        print("离线验收全部通过（模拟固件证据）" if ok else "离线验收未通过，请检查失败项。")
    return int(not ok)


if __name__ == "__main__":
    raise SystemExit(main())
