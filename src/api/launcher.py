"""独立桌面入口，冒烟检查无需导入图形库。"""
import argparse
import json
import multiprocessing
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

from .bridge import ForgeLabApi, ROOT


def _report(path, result):
    line = json.dumps(result, ensure_ascii=False)
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        stream = tempfile.NamedTemporaryFile(dir=path.parent, delete=False)
        tmp = Path(stream.name)
        try:
            with stream:
                stream.write((line + "\n").encode("utf-8"))
            tmp.replace(path)
        finally:
            tmp.unlink(missing_ok=True)
    if sys.stdout is not None:
        print(line, flush=True)


def _verify_webview(api, index, path):
    result = dict(ok=False, title="", root_children=0, error="WebView2 未完成加载")

    def timeout():
        # A blocked native start/evaluate/destroy cannot be cancelled from Python.
        try:
            _report(path, dict(result, ok=False, error="WebView2 超时"))
        finally:
            os._exit(1)

    def probe():
        try:
            if webview.renderer != "edgechromium":
                raise RuntimeError(f"未启用 WebView2，实际渲染器为 {webview.renderer}")
            deadline = time.monotonic() + 18
            while time.monotonic() < deadline:
                state = win.evaluate_js(
                    "({title:document.title, root_children:document.getElementById('root')?.childElementCount || 0})")
                if state:
                    result.update(state)
                    if state["root_children"] > 0 and state["title"]:
                        result.update(ok=True, error="")
                        break
                time.sleep(0.15)
        except Exception as exc:
            result.update(ok=False, error=str(exc))
        finally:
            win.destroy()

    timer = threading.Timer(20, timeout)
    timer.daemon = True
    timer.start()
    try:
        import webview
        if not index.is_file():
            raise FileNotFoundError(index)
        win = webview.create_window("ForgeLab", url=str(index), js_api=api, hidden=True)
        api._set_window(win, frameless=False)
        webview.start(probe, gui="edgechromium", http_server=True, private_mode=True)
    except Exception as exc:
        result.update(ok=False, error=str(exc))
    finally:
        timer.cancel()
    _report(path, result)
    return int(not result["ok"])


def main(argv=None):
    parser = argparse.ArgumentParser(description="ForgeLab 桌面工作台")
    parser.add_argument("--db", type=Path)
    parser.add_argument("--dev-url")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--smoke-file", type=Path)
    parser.add_argument("--verify-webview", action="store_true")
    parser.add_argument("--native-frame", action="store_true")
    args = parser.parse_args(argv)
    api = ForgeLabApi(args.db)
    index_html = ROOT / "frontend/dist/index.html"
    if args.verify_webview:
        return _verify_webview(api, index_html, args.smoke_file)
    if args.smoke or args.smoke_file:
        health = api.health()
        listing = api.list_projects()
        result = dict(health=health, project_count=len(listing.get("items", [])))
        if args.smoke_file:
            result.update(frontend_ready=index_html.is_file(),
                          mcp_exe_ready=Path(sys.executable).resolve().with_name("ForgeLab-MCP.exe").is_file())
        _report(args.smoke_file, result)
        return int(not (health["ok"] and listing["ok"]))

    if args.dev_url:
        target = urlsplit(args.dev_url)
        if target.scheme not in ("http", "https") or target.hostname not in (
                "localhost", "127.0.0.1", "::1"):
            parser.error("开发服务器须为本机 HTTP 或 HTTPS 地址，以保护项目数据。")
        page = dict(url=args.dev_url)
    elif index_html.is_file():
        page = dict(url=str(index_html))
    else:
        page = dict(html="""<!doctype html><html lang="zh-CN"><meta charset="utf-8">
            <title>ForgeLab</title><body style="margin:10%;font:18px/1.7 system-ui;background:#F7F8FA">
            <h1>请先构建 ForgeLab 前端</h1><p>在项目根目录打开终端，依次执行</p>
            <pre>cd frontend
npm install
npm run build</pre><p>生成 frontend/dist/index.html 后，重新启动 ForgeLab-Next.cmd。</p>
            </body></html>""")

    import webview
    win = webview.create_window("ForgeLab", **page, js_api=api, width=1280, height=820,
                                frameless=not args.native_frame, easy_drag=False,
                                min_size=(960, 640), background_color="#F7F8FA", text_select=True)
    api._set_window(win, frameless=not args.native_frame)
    webview.start(gui="edgechromium", http_server=True, private_mode=True)
    return 0


if __name__ == "__main__":
    multiprocessing.freeze_support()
    raise SystemExit(main())
