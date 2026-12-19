"""Frozen entry point. An explicit smoke mode logs to a newly created file."""
from contextlib import redirect_stderr, redirect_stdout
import json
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


def _offline_multi_source_smoke():
    import src.web_intake as intake

    def denied(*args, **kwargs):
        raise AssertionError("offline multi-source analyzer attempted live network")

    old_fetch = intake.fetch
    intake.fetch = denied
    try:
        first = intake.analyze_sources(
            project_text="V3.4.5 必下原理图 Lumen-Synthetic.eprj3\n网盘：https://pan.quark.cn/s/ForgeLabSynthetic012",
            video_text="教程：https://www.bilibili.com/video/BV1Zz4y1W7Q0/",
            disk_text="固件 Lumen-Synthetic-v3.4.5.hex\n外壳 Lumen-Case.stl")
        # A second project uses three text sources without any URL at all.
        second = intake.analyze_sources(
            project_text="V7.8.9 物料清单 Autumn-Synthetic-BOM.csv",
            video_text="作者置顶：配套源码 Autumn-Synthetic-Build.uvprojx",
            disk_text="外壳 Autumn-Case.stl")
        first_text = json.dumps(first, ensure_ascii=False)
        second_text = json.dumps(second, ensure_ascii=False)
        for clue in ("Lumen-Synthetic.eprj3", "ForgeLabSynthetic012", "BV1Zz4y1W7Q0",
                     "Lumen-Synthetic-v3.4.5.hex", "Lumen-Case.stl"):
            if clue not in first_text or clue in second_text:
                raise AssertionError("public material missing or leaked between projects: " + clue)
        for clue in ("Autumn-Synthetic-BOM.csv", "Autumn-Synthetic-Build.uvprojx", "Autumn-Case.stl"):
            if clue not in second_text:
                raise AssertionError("unrelated no-URL project did not receive its own materials")
        prompt = intake.prepare_ai_materials(
            project_text="原理图 Lumen-Synthetic.eprj3\n网盘：https://pan.quark.cn/s/ForgeLabSynthetic012?pwd=PrivateSmokeCode",
            video_text="教程 https://www.bilibili.com/video/BV1Zz4y1W7Q0/\n提取码：FakeExtractX7",
            disk_text="固件 Lumen-Synthetic-v3.4.5.hex\nAPI_KEY: FakeApiKeyNeverSend012")
        hidden = ("ForgeLabSynthetic012", "PrivateSmokeCode", "BV1Zz4y1W7Q0",
                  "FakeExtractX7", "FakeApiKeyNeverSend012")
        if not isinstance(prompt, str) or any(v in prompt for v in hidden):
            raise AssertionError("offline AI preview included a URL, access code or secret")
        if "Lumen-Synthetic.eprj3" not in prompt or "Lumen-Synthetic-v3.4.5.hex" not in prompt:
            raise AssertionError("offline AI question lost usable material context")
    finally:
        intake.fetch = old_fetch
    print("URL multi-source=offline independent projects, disk and video clues")
    print("URL AI preview=offline redaction, no request")


def _offline_public_url_smoke():
    from src.web_intake.public_page import analyze_public_url

    source = "https://example.org/open-hardware/forgelab-package-smoke"
    visited = []

    def fixture(url):
        visited.append(url)
        return ("<html><head><title>Fixture</title></head><body><main>"
                "<article itemprop='articleBody'><h1>Portable sample</h1>"
                "<p>V4.2.1 必须下载原理图 Smoke-Generic-Drawing.eprj3</p>"
                "<p>固件见作者网盘，按板版复核。</p><script>NotPublicSource123</script>"
                "</article></main></body></html>", "text/html")

    report = analyze_public_url(source + "?tracking=NoTrackFixture123", fetcher=fixture)
    text = json.dumps(report, ensure_ascii=False)
    if visited != [source] or report.get("source_status") != "live" or not report.get("items") or (
            "Smoke-Generic-Drawing.eprj3" not in report.get("public_excerpt", "")
            or "NoTrackFixture123" in text or "NotPublicSource123" in text):
        raise AssertionError("one pasted URL did not produce the safe public-excerpt fixture")
    print("public URL backend=offline fixture, single page and sanitized excerpt")


def _offline_gzip_smoke():
    """Exercise actual bounded decoder behind an entirely fake transport."""
    from email.message import Message
    from gzip import compress
    from io import BytesIO
    from types import SimpleNamespace
    from src.web_intake import public_page as page

    source = "https://example.org/open-hardware/gzip-package-smoke"
    html = "<article>ForgeLab fake compressed public excerpt</article>"
    compressed = compress(html.encode("utf-8"))
    requests = []

    def transport(host, deadline):
        if host != "example.org":
            raise AssertionError("unexpected host in an offline fixture")
        headers = Message()
        headers["Content-Type"] = "text/html; charset=utf-8"
        headers["Content-Encoding"] = "gzip"
        stream = BytesIO(compressed)

        def record(method, target, headers):
            requests.append((method, target))

        return SimpleNamespace(
            sock=SimpleNamespace(settimeout=lambda _: None, close=lambda: None, shutdown=lambda _: None),
            connect=lambda: None, request=record, close=lambda: None,
            getresponse=lambda: SimpleNamespace(status=200, headers=headers, read1=stream.read1,
                                               close=stream.close))

    previous = page._PinnedHTTPS
    page._PinnedHTTPS = transport
    try:
        body, media = page._fetch_public(source)
        if body != html or media != "text/html" or requests != [("GET", "/open-hardware/gzip-package-smoke")]:
            raise AssertionError("the bounded gzip fixture produced an unexpected result")
    finally:
        page._PinnedHTTPS = previous
    print("public gzip=offline fixture, bounded decoder")


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-log":
        path = Path(sys.argv[2])
        # Only write where the developer explicitly asked; never replace a previous log.
        with path.open("x", encoding="utf-8") as out:
            with redirect_stdout(out), redirect_stderr(out):
                sys.argv[:] = [sys.argv[0], "--smoke"]
                try:
                    _offline_url_smoke()
                    _offline_multi_source_smoke()
                    _offline_public_url_smoke()
                    _offline_gzip_smoke()
                    workbench()
                except BaseException:
                    traceback.print_exc()
                    return 1
        return 0
    workbench()
    return 0


if __name__ == "__main__":
    sys.exit(main())
