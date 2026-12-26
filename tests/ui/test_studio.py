"""No external network or keys. Isolate each Tk instance and the real provider parser."""
import json
from pathlib import Path
import tempfile
import time
import tkinter as tk
import unittest
from unittest.mock import patch

from src.web_intake import PET, PET_PACK
from src.web_intake.public_page import analyze_public_url
from src.web_intake.plan import make_plan,parse_advice
from src.ui.preview import Workbench
from src.ui.analysis_dialog import AnalysisDialog

VIDEO="https://www.bilibili.com/video/BV1XRhyzGE2E/"
HTML=f"""<html><head><title>桌面宠物</title></head><article>
V1.2.0 资料汇总 <a href="https://pan.quark.cn/s/old">旧版</a><br>
V1.2.1 资料汇总 <a href="{PET_PACK}">{PET_PACK}</a><br>
V1.2 / V1.2.1 教程 <a href="{VIDEO}">{VIDEO}</a></article></html>"""


def fetch(url=PET,html=HTML):
    return analyze_public_url(url,fetcher=lambda _: (html,"text/html"))


def answer(plan):
    return json.dumps({"id":plan["id"],"steps":[[f"{i}.1",f"建议核对第 {i} 阶段的资料"] for i in range(1,6)]},
                      ensure_ascii=False)


class PlanTests(unittest.TestCase):
    def test_separate_board_access(self):
        p=fetch()
        self.assertEqual(p["source_status"],"live")
        self.assertEqual({r["url"] for r in p["items"]},{VIDEO,PET_PACK})
        self.assertIn("待补",make_plan(p)["groups"][1][1].source)

    def test_no_wrong_revision(self):
        for change in ("V1.2.0 资料汇总","V1.2.1 失效资料汇总","V1.2.0 V1.2.1 资料汇总"):
            self.assertEqual(fetch(html=HTML.replace("V1.2.1 资料汇总",change))["source_status"],"snapshot")

    def test_another_project_never_inherits_pet(self):
        other=fetch("https://oshwhub.com/user/clock", "<article>桌面时钟物料清单：DS3231 模块和显示屏。需要组装外壳，下载时钟程序。</article>")
        plan=make_plan(other)
        self.assertFalse(plan["pet"])
        self.assertNotIn("SG90",plan["prompt"])
        self.assertIn("DS3231",plan["prompt"])

    def test_extracted_parts_are_source_bound(self):
        p=make_plan(fetch())
        data=json.loads(answer(p))
        data["parts"]=["SG90","STM32F103C8T6"]
        self.assertEqual(parse_advice(json.dumps(data),p)[1][0],("SG90","1.3"))
        data["parts"]=["invented-component"]
        with self.assertRaises(ValueError):
            parse_advice(json.dumps(data),p)

    def test_replies_bound_to_plan(self):
        p=make_plan(fetch())
        q=make_plan(fetch(),"CI-03T",True)
        self.assertEqual(len(parse_advice(answer(p),p)[0]),5)
        for text in (answer(q),answer(p).replace("1.1","1.66"),answer(p).replace("2.1","3.1"),
                     answer(p).replace("建议","https://evil.invalid/"),"[]"):
            with self.assertRaises(ValueError):
                parse_advice(text,p)
        self.assertIn("jx_ci_03t",q["prompt"])
        self.assertNotIn("jx_ci_03t",make_plan(fetch(),"SU-03T1")["prompt"])


class ScreenTests(unittest.TestCase):
    def setUp(self):
        self.root=tk.Tk()
        self.root.withdraw()
        self.host=Workbench(self.root,public_demo=True)
        self.s=self.host.studio
        self.s.reader=fetch
        self.root.update()

    def tearDown(self):
        self.host.close()

    def wait(self, test):
        until=time.monotonic()+6
        while not test() and time.monotonic()<until:
            self.root.update()
            time.sleep(.015)
        self.assertTrue(test())

    def test_entry_and_switch(self):
        self.s.example()
        self.wait(lambda:self.s.plan is not None)
        self.assertEqual(len(self.s.plan["facts"]),27)
        self.s.mark(0)
        self.assertEqual(self.s.count(0),1)
        with patch("src.ui.studio.messagebox.askyesno",return_value=True):
            self.s.configure_project("SU-03T1",True)
        self.assertEqual(len(self.s.plan["facts"]),26)
        self.assertFalse(self.s.checked)
        for i in range(5):
            self.s.select(i)
            self.root.update()
        self.s.apply(answer(self.s.plan))
        self.assertEqual(len(self.s.ai),5)

    def test_save_resume_checked_and_stale(self):
        self.s.load(fetch())
        self.s.select(3)
        self.s.mark(1)
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"记录.json"
            with patch("src.ui.studio.filedialog.asksaveasfilename",return_value=str(f)):
                self.assertTrue(self.s.save())
            r=self.s.read_record(f)
            self.s.restore(fetch(),r)
            self.assertEqual(self.s.checked,{"4.2"})
            r["id"]="unexpected"
            self.s.restore(fetch(),r)
            self.assertFalse(self.s.checked)

    def test_client_uses_confirmed_transport(self):
        self.s.load(fetch())
        h=self.host.help
        h.model.set("example")
        h.key.set("not-a-real-test-key")
        calls=[]
        def fake(url,key,body,timeout,stop):
            calls.append(json.loads(body))
            return 200,json.dumps({"choices":[{"message":{"content":answer(self.s.plan)}}]}).encode()
        with patch("src.providers.compatible._request",side_effect=fake):
            dialog=AnalysisDialog(self.s)
            self.assertEqual(calls,[])
            dialog.send((h.base.get(),h.model.get(),self.s.plan["prompt"],h.key.get()))
            self.wait(lambda:not dialog.winfo_exists())
            self.assertEqual(len(calls),1)
            self.assertEqual(len(self.s.ai),5)
            self.assertFalse(self.s.checked)

    def test_no_api_web_path_and_cancel(self):
        self.s.load(fetch())
        with patch("src.providers.compatible._request",side_effect=AssertionError):
            dialog=AnalysisDialog(self.s)
            dialog.preview(web=True)
            dialog.options()
            dialog.close()
            self.s.home()
            self.s.example()
            self.s.cancel()
            self.root.update()
            self.assertIsNone(self.s.job)
