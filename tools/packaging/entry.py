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


def _offline_guide_smoke():
    from src.web_intake.guide import build_guide

    got = build_guide(dict(source_status="pasted", items=[
        dict(title="物料清单候选", source="项目说明", version="V1.2.1", priority="required"),
        dict(title="视频教程入口", source="作者置顶", version="V1.2.1", priority="optional"),
        dict(title="固件候选", source="网盘可见文件名", version="V1.2.1", priority="conditional"),
    ]))
    cards = got.get("cards", [])
    if [x.get("id") for x in cards] != ["material", "download", "tutorial", "verify", "flash"]:
        raise AssertionError("guide did not preserve the five step ordering")
    first, _, tutorial, _, flash = cards
    if first["status"] != "has_clues" or tutorial["status"] != "has_clues" or flash["status"] != "needs_evidence":
        raise AssertionError("a clue was confused with proof of a completed or safe action")
    if first["items"][0]["priority"] != "required" or tutorial["items"][0]["priority"] != "optional":
        raise AssertionError("guide confused required BOM with optional tutorial")
    if first["items"][0]["version"] != "V1.2.1" or "项目说明" not in first["items"][0]["source"]:
        raise AssertionError("first step lost the source or board version")
    no_clues = build_guide({})
    if len(no_clues.get("cards", [])) != 5 or any(
            x.get("status") != "needs_evidence" for x in no_clues["cards"]):
        raise AssertionError("empty guide guessed readiness")
    print("guide core=offline BOM/tutorial separated, source and version retained, flash gated")
    from src.web_intake.public_page import analyze_public_url
    html = ("<main><article><h1>开源控制器</h1>"
            "<p>固件没有上传；只有 OTA patch.bin，不能拿来首刷。</p>"
            "<p>教程没有上传。</p><p>图纸没有发布。</p></article></main>")
    negative = build_guide(analyze_public_url(
        "https://example.org/forgelab-package-smoke/negatives",
        fetcher=lambda _: (html, "text/html")))
    steps = {x["id"]: x for x in negative["cards"]}
    download = steps["download"]["items"]
    if (len(download) != 1 or not download[0]["title"].startswith("升级／OTA")
            or download[0].get("filename") != "patch.bin"
            or download[0].get("access_kind") != "author_page"
            or steps["tutorial"]["status"] != "needs_evidence" or steps["tutorial"]["items"]
            or steps["flash"]["status"] != "needs_evidence" or steps["flash"]["items"]):
        raise AssertionError("the guide turned explicitly unavailable materials into usable candidates")
    print("guide noun-first=offline negation respected")


def _offline_ai_workflow_smoke():
    from src.web_intake.ai_review import build_review, format_review, parse_review
    from src.web_intake.public_page import analyze_public_url

    source = "https://example.org/open-hardware/forgelab-ai-smoke"
    visits = []
    html = ("<main><article itemprop='articleBody'><h1>示例控制器</h1>"
            "<p>V6.7.8 必须核对<a href='/open-hardware/download/Lumen-BOM-v6.7.8.csv'>下载物料清单</a></p>"
            "<p><a href='https://github.com/forgelab-smoke/public-example/releases/download/v6.7.8/Lumen-v6.7.8.eprj3'>下载同版工程图</a></p>"
            "<p><a href='https://pan.quark.cn/s/ForgeLabSynthetic016'>网盘领取资料</a></p>"
            "<p><a href='https://www.bilibili.com/video/BV1Zz4y1W7Q0/'>作者视频教程</a></p>"
            "</article></main>")

    def fixture(url):
        visits.append(url)
        return html, "text/html"

    analyzed = analyze_public_url(source, fetcher=fixture)
    refs = analyzed.get("items", [])
    kinds = {row.get("access_kind") for row in refs}
    if visits != [source] or not {"direct_artifact", "netdisk", "tutorial"} <= kinds:
        raise AssertionError("offline public fixture did not distinguish source-linked artifact, file-host entry and tutorial")
    review = build_review(analyzed, context="板版 V6.7.8；API_KEY: MockSecret016NeverSend")
    by_kind = {row["category"]: row for row in review["evidence"]}
    if set(by_kind) != {"material", "download", "tutorial"} or "MockSecret016NeverSend" in review["prompt"]:
        raise AssertionError("usable AI context lost its bounded evidence or copied a secret")
    simulation = {section: [{"evidence_id": by_kind[kind]["id"], "priority": "first"}]
                  for section, kind in (("materials", "material"), ("downloads", "download"),
                                        ("tutorials", "tutorial"))}
    eid = by_kind["material"]["id"]
    simulation["next_actions"] = [{"action": "locate_bom", "evidence_ids": [eid]}]
    text = format_review(parse_review(json.dumps(simulation), review))
    if eid not in text or "来源" not in text:
        raise AssertionError("accepted simulated review did not render its actual source references")
    simulation["materials"][0]["evidence_id"] = "E99"
    try:
        parse_review(json.dumps(simulation), review)
    except ValueError:
        pass
    else:
        raise AssertionError("unknown model-generated evidence ID was accepted")
    print("AI workflow core=offline source clues/redacted evidence/mock review/unknown ID rejected")
    from src.web_intake import analyze_sources
    absent = analyze_sources(project_text="暂未提供其他固件。")
    if any("固件候选" in row.get("title", "") for row in absent["items"]):
        raise AssertionError("raw materials still mislabel explicitly unavailable firmware as a candidate")
    print("public absence=raw unavailable candidate excluded")


def _frozen_mcp_handoff_smoke():
    """Verify what the onboarded user copies, without touching a client's files."""
    if not getattr(sys, "frozen", False):
        return
    from src.ui.help_view import mcp_snippet

    expected = Path(sys.executable).with_name("ForgeLab-MCP.exe")
    opencode = json.loads(mcp_snippet("opencode"))["mcp"]["servers"]["forgelab"]
    codex = mcp_snippet("codex").splitlines()
    if (not expected.is_file() or opencode != {"type": "local", "command": [str(expected)]}
            or len(codex) != 2 or codex[0] != "[mcp_servers.forgelab]"
            or not codex[1].startswith("command = ")
            or json.loads(codex[1].removeprefix("command = ")) != str(expected)):
        raise AssertionError("AI client snippets did not point at the portable sibling MCP executable")
    print("AI client config=frozen sibling stdio path, no config writes")


def main():
    import os
    os.environ.update(PYDANTIC_AI_NO_BANNER="1",PYDANTIC_AI_NO_VERSION_CHECK="1")
    if len(sys.argv)>=4 and sys.argv[1]=="--verify-public-agent":
        from src.ui.agent_verify import verify
        verify(sys.argv[3:],sys.argv[2],os.environ.pop("FORGELAB_VERIFY_GO",""))
        return 0
    if len(sys.argv) == 3 and sys.argv[1] == "--smoke-log":
        path = Path(sys.argv[2])
        # Only write where the developer explicitly asked; never replace a previous log.
        with path.open("x", encoding="utf-8") as out:
            with redirect_stdout(out), redirect_stderr(out):
                sys.argv[:] = [sys.argv[0], "--smoke"]
                try:
                    from src.agent_lab.trial import Plan
                    from src.agent_lab.browser import visible
                    from playwright.sync_api import sync_playwright
                    with sync_playwright() as p:
                        print("agent imports PASS",p.chromium.name)
                    _offline_url_smoke()
                    _offline_multi_source_smoke()
                    _offline_public_url_smoke()
                    _offline_gzip_smoke()
                    _offline_guide_smoke()
                    _offline_ai_workflow_smoke()
                    _frozen_mcp_handoff_smoke()
                    workbench()
                except BaseException:
                    traceback.print_exc()
                    return 1
        return 0
    if "--classic" in sys.argv:
        sys.argv.remove("--classic")
        workbench()
    else:
        from src.ui.workshop import launch
        try:
            launch(sys.argv[2] if len(sys.argv)==3 and sys.argv[1]=="--workshop-smoke" else None)
        except Exception:
            if "--workshop-smoke" in sys.argv:
                raise
            workbench()
    return 0


if __name__ == "__main__":
    sys.exit(main())
