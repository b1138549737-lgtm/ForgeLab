import unittest
from io import BytesIO
from zipfile import ZipFile
from unittest.mock import patch

from .reader import Library
from .research import Research
from .resources import inspect, get, repository


class Attachments(unittest.TestCase):
    def test_archive_not_run(self):
        buf=BytesIO()
        with ZipFile(buf,"w") as z:
            z.writestr("PCB下单必读.txt","先核对版本 A")
            z.writestr("BOM.csv","型号,数量\nABC123,4")
            z.writestr("run.exe","DO_NOT_READ")
        result=inspect("pack.zip",buf.getvalue())
        self.assertIn("核对版本",result)
        self.assertIn("ABC123",result)
        self.assertIn("4",result)
        self.assertNotIn("DO_NOT_READ",result)

    def test_unsafe(self):
        buf=BytesIO()
        with ZipFile(buf,"w") as z:
            z.writestr("../bom.csv","test")
        with self.assertRaises(ValueError):
            inspect("test.zip",buf.getvalue())
        for bad in ("https://localhost/x","https://api.github.com/../private","https://example.org/f.zip",
                    "https://static.oshwhub.com/x?token=abc","https://oshwhub.com@other.com/x"):
            with self.assertRaises(ValueError):
                get(bad)

    def test_plain_csv(self):
        self.assertIn("partition",inspect("parts.csv",b"partition,type\nnvs,data"))

    def test_lfs(self):
        with self.assertRaises(ValueError):
            inspect("bom.csv",b"version https://git-lfs.github.com/spec/v1")

    def test_tree(self):
        import json
        data={"sha":"b"*40,"tree":[dict(path=name,mode="100644",type="blob",sha="a"*40,size=42)
                                    for name in ["secrets.txt","fw/main.cpp","pcb.zip","docs/README.md"]]}
        with patch("src.agent_lab.resources.get",return_value=json.dumps(data)):
            sha,files,partial=repository("author/repo")
        self.assertEqual(len(files),3)
        self.assertFalse(partial)


class Tools(unittest.IsolatedAsyncioTestCase):
    async def test_ids(self):
        lib=Library()
        lib.links=["https://github.com/org/project","https://fake.com/f.zip","https://github.com/org/project.git"]
        tools=Research("https://oshwhub.com/a/b",lib)
        self.assertEqual(tools.repos,{"G1":"org/project"})
        self.assertFalse(tools.files)
        self.assertIn("error",await tools.inspect_attachment("https://example.org/"))
        self.assertIn("error",await tools.github_tree("G2"))

    async def test_cached(self):
        lib=Library()
        lib.links=["https://oshwhub.com/a.csv"]
        tools=Research("https://oshwhub.com/a/b",lib)
        with patch("src.agent_lab.research.get",return_value=b"Model,Qty\nABC123,2") as fetch:
            self.assertIn("ABC123",(await tools.inspect_attachment("F1"))["F1"])
            await tools.inspect_attachment("F1")
            fetch.assert_called_once()

    async def test_dynamic_page(self):
        import asyncio
        from .browser import visible
        from playwright.sync_api import sync_playwright
        def local():
            with sync_playwright() as p:
                browser=p.chromium.launch(channel="msedge",chromium_sandbox=True)
                try:
                    page=browser.new_page()
                    page.set_content("""<main>模拟页面</main><script>setTimeout(()=>{
                      document.querySelector('main').innerHTML='<a href="https://oshwhub.com/a.zip">附件</a>'
                    },100)</script>""")
                    page.locator("main a").wait_for(timeout=4000)
                    return visible(page)
                finally:
                    browser.close()
        result=await asyncio.to_thread(local)
        self.assertIn("附件",result["lines"])
        self.assertIn("https://oshwhub.com/a.zip",result["links"])

class PriceTests(unittest.TestCase):
    def test_price_is_not_quantity(self):
        from src.web_intake.bom import table_rows, paired
        rows=table_rows([["型号","数量","位号","价格","备注"],
                         ["ABC123",2,"U1,U2","公式待核",""],
                         ["ABC234","公式待核","U3","公式待核",""],
                         ["ABC567",1,"U4","","公式待核"]],"模拟")
        self.assertEqual([r["qty"] for r in paired(rows)],[2])

    def test_promotion_footer(self):
        from src.web_intake.bom import table_rows
        rows=table_rows([["规格","数量"],["ABC123",2],["立创商城优惠券领取链接",""]],"模拟")
        self.assertEqual(len(rows),1)
        self.assertFalse(table_rows([["数量","立创商城编号"],["","立创商城优惠券领取链接"]],"模拟"))
