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
                    workbench()
                except BaseException:
                    traceback.print_exc()
                    return 1
        return 0
    workbench()
    return 0


if __name__ == "__main__":
    sys.exit(main())
