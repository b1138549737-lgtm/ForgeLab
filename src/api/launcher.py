"""独立桌面入口，冒烟检查无需导入图形库。"""
import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit

from .bridge import ForgeLabApi, ROOT


def main(argv=None):
    parser = argparse.ArgumentParser(description="ForgeLab 桌面工作台")
    parser.add_argument("--db", type=Path)
    parser.add_argument("--dev-url")
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--native-frame", action="store_true")
    args = parser.parse_args(argv)
    api = ForgeLabApi(args.db)
    if args.smoke:
        health = api.health()
        listing = api.list_projects()
        print(json.dumps(dict(health=health, project_count=len(listing.get("items", []))),
                         ensure_ascii=False))
        return int(not (health["ok"] and listing["ok"]))

    index_html = ROOT / "frontend/dist/index.html"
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
    raise SystemExit(main())
