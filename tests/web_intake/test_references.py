import unittest
from unittest.mock import Mock, patch
from src.web_intake.public_page import analyze_public_url
from src.web_intake.guide import build_guide
from src.web_intake.references import classify_reference

SITE="https://docs.example.org/maker/board"


class ReferenceTests(unittest.TestCase):
    def test_author_anchors_classify_safe_artifact_share_tutorial_not_executable(self):
        f=Mock(return_value=("""<main><article><h1>Build notes</h1>
          <a href="/downloads/BOM_V1.2.1.xlsx?account=hidden">BOM_V1.2.1.xlsx</a>
          <a href="https://github.com/org/board/releases/download/v1.2.1/main-v1.2.1.hex">V1.2.1 固件</a>
          <a href="https://github.com/org/board/releases/download/v1.2.1/install.exe">必下工具</a>
          <a href="https://pan.quark.cn/s/abc123?pwd=s3cr3t">作者资料</a>
          <a href="https://www.youtube.com/watch?v=5qap5aO4i6Y&t=123">视频教程</a>
          <a href="https://b23.tv/ShortLink">另一个视频</a>
          <a href="//private.local/payload.zip">隐私项目</a>
          <a href="/docs/release.html">发布说明</a></article></main>""","text/html"))
        with patch("socket.getaddrinfo",side_effect=AssertionError):
            result=analyze_public_url(SITE,fetcher=f)
        f.assert_called_once_with(SITE)
        rows=result["items"]
        self.assertEqual(result["source_status"],"live")
        kinds={i.get("access_kind") for i in rows}
        self.assertTrue({"direct_artifact","netdisk","tutorial","author_page"}<=kinds)
        self.assertIn("BOM_V1.2.1.xlsx",{i.get("filename") for i in rows})
        self.assertIn("main-v1.2.1.hex",{i.get("filename") for i in rows})
        by_provider={i.get("provider"):i for i in rows if i.get("provider")}
        self.assertEqual(by_provider["YouTube"]["action_url"],"https://www.youtube.com/watch?v=5qap5aO4i6Y")
        self.assertIsNone(by_provider["哔哩哔哩短链"]["action_url"])
        self.assertEqual(by_provider["夸克网盘"]["action_url"],"https://pan.quark.cn/s/abc123")
        self.assertTrue(all(i.get("authorship")=="linked_by_source" for i in rows if i.get("action_url")))
        self.assertNotIn("install.exe",{i.get("filename") for i in rows})
        self.assertNotIn("s3cr3t",repr(result))
        cards={x["id"]:x for x in build_guide(result)["cards"]}
        self.assertEqual(cards["material"]["items"][0]["access_kind"],"direct_artifact")
        self.assertEqual(cards["flash"]["status"],"needs_evidence")
        self.assertGreater(len(cards["tutorial"]["items"]),0)

    def test_recognize_named_files_on_verified_oshwhub_dom_only(self):
        markup="""<div class="detail_project-detail__k"><div class="detail_description-content__ABC">
               <p>下载方法见附件“WCH-Link使用说明V2.2.pdf”。</p></div>
            <div class="appendixTable_table__AB"><table><tr><td>BOM_本体_PCB2_2024-10-15.xlsx</td></tr>
            <tr><td>主控源码.zip</td></tr></table></div><div class="comments">fake.zip</div></div>"""
        site="https://oshwhub.com/example/open-board"
        row=analyze_public_url(site,fetcher=lambda u:(markup,"text/html"))
        self.assertEqual(row["source_status"],"live")
        items=[i for i in row["items"] if i.get("filename")]
        self.assertEqual({i["filename"] for i in items},{"WCH-Link使用说明V2.2.pdf","BOM_本体_PCB2_2024-10-15.xlsx","主控源码.zip"})
        self.assertTrue(all(i["access_kind"]=="author_page" and i["url"] is None and i["action_url"]==site for i in items))
        guide={x["id"]:x for x in build_guide(row)["cards"]}
        self.assertEqual(guide["material"]["items"][0]["filename"],"BOM_本体_PCB2_2024-10-15.xlsx")
        self.assertEqual(guide["material"]["items"][0]["action_url"],site)
        self.assertNotIn("fake.zip",repr(row))
        self.assertEqual(analyze_public_url(SITE,fetcher=lambda u:(markup,"text/html"))["source_status"],"unavailable")

    def test_video_identity_is_public_page_not_author_authentication(self):
        source="https://m.bilibili.com/video/BV1XRhyzGE2E"
        html='<head><meta property="og:title" content="桌宠教程 V1.2.1"><meta name="description" content="作者简介公开文字，这个视频有视频教程和物料准备说明。"></head>'
        row=analyze_public_url(source,fetcher=lambda u:(html,"text/html"))
        link=next(i for i in row["items"] if i.get("access_kind")=="tutorial")
        self.assertEqual(link["authorship"],"source_page")
        self.assertEqual(link["action_url"],"https://www.bilibili.com/video/BV1XRhyzGE2E/")
        items=build_guide(row)["cards"][2]["items"]
        self.assertTrue(any(i["authorship"]=="source_page" for i in items))

    def test_no_firmwares_from_negated_and_ota_only_author_text(self):
        html="<article><p>暂未提供其他固件；只有 OTA patch.bin，不适用首刷。首刷未单独发布。</p></article>"
        row=analyze_public_url(SITE,fetcher=lambda u:(html,"text/html"))
        cards={x["id"]:x for x in build_guide(row)["cards"]}
        self.assertEqual(cards["flash"]["items"],[])
        self.assertNotIn("固件候选",{x["title"] for x in row["items"]})
        self.assertTrue(any("OTA" in x["title"] for x in cards["download"]["items"]))
        html="<article><p>普通固件 first.hex；暂未提供其他固件。只另有 OTA patch.bin。</p></article>"
        row=analyze_public_url(SITE,fetcher=lambda u:(html,"text/html"))
        flash=build_guide(row)["cards"][4]
        self.assertTrue(any(i.get("filename")=="first.hex" for i in flash["items"]))
        self.assertNotIn("patch.bin",repr(flash["items"]))

    def test_scripts_and_bad_links_never_gain_an_open_action(self):
        cases=("file:///private/target.pdf","http://docs.example.org/wire.pdf","https://127.0.0.1/target.pdf",
               "https://user@docs.example.org/data.zip","https://docs.example.org/%2ff/bad.zip",
               "https://docs.example.org/../unsafe.hex","https://docs.example.org/cat.exe.zip",
               "https://docs.example.org/download.ps1","https://example.org/unrelated.zip")
        for link in cases:
            with self.subTest(link=link):
                self.assertIsNone(classify_reference(link,SITE,"资料下载"))
        row=analyze_public_url(SITE,fetcher=lambda u:("<article><p>项目只有公开说明和教程指引。</p>"
                "<script>var payload='https://github.com/o/r/releases/download/v1.0.0/a.zip';</script></article>","text/html"))
        self.assertFalse(any(i.get("access_kind")=="direct_artifact" for i in row["items"]))


if __name__=="__main__":
    unittest.main()
