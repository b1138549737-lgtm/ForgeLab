import unittest
from unittest.mock import patch

from src.web_intake.guide import build_guide

DEST="https://docs.example.org/lab/controller"


def row(title,*,url=None,note="",version="2.1.0",priority="conditional",source="原发布页"):
    return dict(title=title,url=url,note=note,priority=priority,source=source,version=version)


def stages(result):
    return {x["id"]:x for x in result["cards"]}


class GuideTests(unittest.TestCase):
    def test_every_source_and_shape_can_render_five_cards(self):
        for payload in ({},None,12,{"source_status":"unavailable","source_url":DEST,"title":"读不到"},
                        {"source_status":"pasted","items":[]},{"source_status":["invalid"],"items":{}}):
            result=build_guide(payload)
            self.assertEqual([x["id"] for x in result["cards"]],["material","download","tutorial","verify","flash"])
            self.assertEqual([x["action"] for x in result["cards"]],
                             ["copy_checklist","local_intake","open_source","help","copy_flash_checklist"])
            for card in result["cards"]:
                self.assertEqual(card["status"],"needs_evidence")
                self.assertTrue(card["next_action"])
                self.assertTrue(card["checks"])

    def test_does_not_classify_tutorial_entry_as_artifact(self):
        payload=dict(source_status="live",source_url=DEST+"?share=123",title="传感器项目",items=[
            row("物料清单候选",note="项目 V2.1.0 列了端子与传感器，型号在 BOM",priority="required"),
            row("教程／资料入口",url="https://www.bilibili.com/video/BV1234567890/",priority="optional"),
            row("图纸／工程候选",url="https://github.com/demo/upstream/board.zip",priority="required"),
            row("固件候选",note="固件名 app.bin；配套情况未核对"),
            row("网盘入口未验证",url="https://pan.quark.cn/s/demo",priority="conditional"),
            row("升级／OTA 候选",note="OTA 文件，仅更新"),
        ])
        with patch("socket.getaddrinfo",side_effect=AssertionError("IO not allowed")),patch("builtins.open",side_effect=AssertionError("no disk")):
            result=build_guide(payload)
        cards=stages(result)
        self.assertEqual(result["source_url"],DEST)
        self.assertEqual(result["source_status"],"live")
        self.assertEqual([x["title"] for x in cards["download"]["items"]],
            ["图纸／工程候选","固件候选","网盘入口未验证","升级／OTA 候选"])
        self.assertEqual([x["title"] for x in cards["tutorial"]["items"]],["教程／资料入口"])
        self.assertEqual(cards["tutorial"]["items"][0]["priority"],"optional")
        self.assertEqual(cards["material"]["items"][0]["priority"],"required")
        self.assertIn("本次公开页面",cards["material"]["items"][0]["source"])
        self.assertEqual(cards["material"]["items"][0]["version"],"2.1.0")
        self.assertEqual(cards["flash"]["status"],"needs_evidence")
        self.assertEqual([x["title"] for x in cards["flash"]["items"]],["固件候选"])
        self.assertIn("本工具不执行烧录",cards["flash"]["next_action"])
        self.assertIn("型号、封装、规格、数量",result["ai_question"])
        self.assertNotIn("https://",result["ai_question"])

    def test_ota_only_protects_flash_and_missing_bom(self):
        card=stages(build_guide(dict(source_status="snapshot",items=[
            row("升级／OTA 固件候选",note="作者历史页的更新包"),
            row("作者说明暂不可取得",note="当前没有 BOM"),
        ])))
        self.assertEqual(card["download"]["status"],"has_clues")
        self.assertIn("历史作者页快照",card["download"]["items"][0]["source"])
        self.assertEqual(card["flash"]["items"],[])
        self.assertEqual(card["material"]["status"],"needs_evidence")

    def test_nonretrieved_fake_items_ignored_while_source_retained(self):
        result=build_guide(dict(source_status="unavailable",source_url=DEST,source_detail="HTTP 403",
                                items=[row("固件候选",url="https://example.org/false.bin")]))
        self.assertEqual(result["source_url"],DEST)
        self.assertEqual(result["source_detail"],"HTTP 403")
        self.assertTrue(all(card["items"]==[] for card in result["cards"]))
        self.assertNotIn("false.bin",repr(result))

    def test_no_unsafe_urls_or_credentials_in_copied_evidence(self):
        urls=["http://docs.example.org/download", "https://127.0.0.1/hw.bin", "javascript:alert(1)",
              "https://u:xxxx@secret.example.org/hw.bin","https://private.local/hw.bin",
              "https://docs.example.org/%2e%2ebin","https://docs.example.org/hw.bin?token=UPSTRSECRET"]
        rows=[row("固件候选",url=u,note=f"指涉{n}号文件；提取码：SHARE9",source="项目公开说明") for n,u in enumerate(urls)]
        result=build_guide(dict(source_status="pasted",source_url="https://internal.local/a",items=rows))
        items=stages(result)["download"]["items"]
        self.assertEqual([x["url"] for x in items],[None]*6+["https://docs.example.org/hw.bin"])
        self.assertEqual(result["source_url"],"")
        self.assertNotIn("SHARE9",repr(result))
        self.assertNotIn("UPSTRSECRET",repr(result))
        self.assertNotIn("xxxx@",repr(result))

    def test_negated_pasted_material_does_not_become_firmware_candidate(self):
        from src.web_intake import analyze_sources
        probe=analyze_sources(project_text="V1.2.1 升级包 release_update.bin；没有释放其他固件。没有列出完整料表或烧录用固件。")
        cards=stages(build_guide(probe))
        self.assertEqual(cards["flash"]["items"],[])
        self.assertEqual([x["title"] for x in cards["download"]["items"]],["升级／OTA 候选"])
        self.assertEqual(cards["material"]["status"],"needs_evidence")
        self.assertIn("可能在资料包内",cards["material"]["summary"])
        source=analyze_sources(project_text="普通固件 first_flash.hex。没有发布其他固件。")
        flash=stages(build_guide(source))["flash"]
        self.assertEqual(len(flash["items"]),1)
        self.assertIn("first_flash.hex",flash["items"][0]["note"])

    def test_noun_first_unavailable_from_public_html_is_not_candidate(self):
        from src.web_intake.public_page import analyze_public_url
        html=("<main><article><h1>开源控制器</h1><p>固件没有上传；只有 OTA patch.bin，不能拿来首刷。</p>"
              "<p>教程没有上传。</p><p>图纸没有发布。</p><p>公开说明仅用来了解项目预期。</p></article></main>")
        analysis=analyze_public_url(DEST,fetcher=lambda url:(html,"text/html"))
        self.assertEqual(analysis["source_status"],"live")
        cards=stages(build_guide(analysis))
        self.assertEqual(cards["flash"]["items"],[])
        self.assertNotIn("图纸／工程候选",[x["title"] for x in cards["download"]["items"]])
        self.assertEqual(cards["tutorial"]["status"],"needs_evidence")
        self.assertTrue(all("OTA" in x["title"] for x in cards["download"]["items"]))
        self.assertTrue(any(x["filename"]=="patch.bin" for x in cards["download"]["items"]))

    def test_explicit_version_in_title_without_guessing_other_rows(self):
        rows=[row("V1.2.1 资料包",version=""),row("V1.2/V1.2.1 教程",version=""),row("教程",version="")]
        cards=stages(build_guide(dict(source_status="snapshot",items=rows)))
        self.assertEqual(cards["download"]["items"][0]["version"],"1.2.1")
        self.assertEqual([m["version"] for m in cards["tutorial"]["items"]],["未标注","未标注"])

    def test_unknown_access_does_not_presume_hardware_or_vendor(self):
        result=build_guide(dict(title="新工程",source_status="live",items=[row("教程／说明线索",url=None)]))
        cards=stages(result)
        self.assertEqual(cards["tutorial"]["status"],"has_clues")
        self.assertEqual(cards["material"]["status"],"needs_evidence")
        self.assertEqual(cards["flash"]["status"],"needs_evidence")
        self.assertNotIn("STM32",repr(result))
        self.assertNotIn("ESP32",repr(result))


if __name__=="__main__":
    unittest.main()
