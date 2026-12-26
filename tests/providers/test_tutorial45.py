import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from src.providers import tutorial45 as t
from src.providers import companion44 as c


class TestLesson(unittest.TestCase):
    def setUp(self):
        self.lib=SimpleNamespace(blocks={"P1":"双层PCB，按键播放音乐。\n序号 | 文件名称 | 下载次数\n暂无数据\n使用模块。\n见 https://example.org/abc",
                                         "A1":"私有资料", "Pnew":"个人笔记"})
        self.b=SimpleNamespace(state={"id":1,"url":"https://oshwhub.com/author/sample"},_snapshot=("音响",self.lib))

    def test_preview(self):
        with patch('src.providers.deep42.completion') as f:
            text=t.request(self.b,1,'')['preview']
            for bad in ["个人笔记","私有资料","example.org","下载次数","暂无数据"]:
                self.assertNotIn(bad,text)
            self.lib.blocks["P1"]="作者更新了方案。"
            with self.assertRaises(ValueError):t.request(self.b,1,text)
            f.assert_not_called()

    def test_preserve_matrix(self):
        self.b.state["url"]="https://oshwhub.com"+c.MATRIX_PATH
        with self.assertRaises(ValueError):t.prompt(self.b,1)

    def test_unsupported_citations(self):
        rows={"P1-1":"双层PCB，按键播放音乐。"}
        item=dict(step=3,ref="P1-1",action="核对图纸中的双层标记",check="能找到两层")
        for change in ({"ref":"P0-0"},{"step":6},{"step":True},{"step":-1},{"action":"立即上电"},{"action":"核对 STM32F103"},{"action":"核对 ATmega328P"}):
            got=t.evaluate(rows,json.dumps(dict(steps=[dict(item,**change)])))
            self.assertFalse(any(i.get("ref") for i in got),change)
        got=t.evaluate(rows,json.dumps(dict(steps=[item])))
        self.assertEqual(len(got),7)
        self.assertEqual(got[2]["ref"],"P1-1")
        self.assertIn("不适用",got[5]["check"])

    def test_guide_change(self):
        def switch(*args):
            self.b.state["id"]=2
            return {}
        with patch('src.providers.deep42.completion',side_effect=switch):
            with self.assertRaises(ValueError):t.request(self.b,1,t.prompt(self.b,1)[0])

    def test_other_project(self):
        req=c.prepare(self.b,1,dict(q="没有响应",step=6,done=0,history=[],version=""))
        self.assertIsNone(req.trace)
        self.assertNotIn("下载次数",req.prompt)
        self.assertNotIn("屏",c.fallback(req,"暂时未知")["action"])

    def test_local_signal_is_not_a_model_citation(self):
        rows={"P1-1":"按键控制音频播放，支持自动回连。","P1-2":"代码在附件中。"}
        got=t.evaluate(rows,'{"steps":[]}')
        self.assertFalse(any(step.get("ref") for step in got))
        self.assertEqual(got[5]["localRef"],"P1-2")
        self.assertEqual(got[6]["localRef"],"P1-1")
        self.assertNotIn("不适用",got[5]["check"])

    def test_alerts_and_weak_evidence(self):
        rows={"P1-1":"电池充电时发热严重。","P1-2":"接口位置顺序相反，丝印还没更新。",
              "P1-3":"程序通过定时器采样","P1-4":"这是项目介绍"}
        self.assertEqual([a['ref'] for a in t.alerts(rows)],['P1-1','P1-2'])
        got=t.evaluate(rows,json.dumps(dict(steps=[dict(step=6,action="检查定时器",check="采样频率",ref="P1-3")])))
        self.assertNotIn('ref',got[5])
        self.assertNotIn('localRef',got[5])

    def test_question_draft_offline(self):
        raw=dict(q="核对过附件名称了，请帮我写一句向作者确认的问题",step=5,done=0,version="",
                 history=[dict(step=5,q="需要固件吗",a="请核对文件名",version="")])
        with patch("src.providers.deep42.completion") as api:
            res=c.exchange(self.b,1,raw,"")
            self.assertIn("作者您好",res["local"]["action"])
            api.assert_not_called()

    def test_all_short_lines_and_history(self):
        self.lib.blocks={"P1":"\n".join(["功能说明第%d段。"%i for i in range(120)])}
        raw=dict(step=6,q="预习，效果有什么差异？",done=0,version="",
                 history=[dict(q="前面的问题%d"%i,a="核实当前版本",step=1,version="") for i in range(6)])
        req=c.prepare(self.b,1,raw)
        self.assertEqual(len(req.lines),120)
        self.assertEqual(len(req.previous),6)
        self.assertIn("功能说明第119段",req.prompt)
        self.assertEqual(req.lines,t.prompt(self.b,1)[1])

    def test_bounded_large(self):
        from src.providers.context45 import collect,LIMIT
        self.lib.blocks={"P1":"\n".join(["材料"*300 for i in range(120)])}
        lines,scope=collect(self.lib)
        self.assertLessEqual(sum(map(len,lines.values())),LIMIT)
        self.assertEqual(scope["范围"],"按容量截取")

    def test_provenance(self):
        from src.providers.context45 import mark_public,collect
        self.lib.partial=False
        self.lib.programs=[dict(name="obj/stage.hex")]
        self.lib.blocks.update(A1="附件目录：资料说明",D2="目录条目",S4="私有资料")
        self.lib.boms=[dict(bom=[["电容","0805"]])]
        mark_public(self.lib,["user.csv"],False)
        self.assertFalse(any(k[0]!="P" for k in collect(self.lib)[0]))
        mark_public(self.lib,[],False)
        self.lib.blocks['A1']="本地补充"
        text,lines=t.prompt(self.b,1)
        for good in ("stage.hex","0805","目录条目","资料说明"):self.assertIn(good,text)
        for bad in ("本地补充","私有资料","obj/"):self.assertNotIn(bad,text)
        req=c.prepare(self.b,1,dict(q="程序在哪",step=5,done=0,version=""))
        ref=next(k for k in lines if k.startswith("P"))
        reply=c.evaluate(req,json.dumps(dict(answer="目录中有stage.hex",action="核对板号",follow="有版本说明吗",ref=ref)))
        self.assertIn("stage.hex",reply["citation"])
        bad=c.evaluate(req,json.dumps(dict(answer="目录中有madeup.hex",action="核对板号",follow="有版本说明吗",ref=ref)))
        self.assertEqual(bad["kind"],"local")

    def test_logic_pins_are_not_bom(self):
        got=t.evaluate({"P1-1":"计时器和芯片有Q0~Q9输出"},json.dumps(dict(steps=[
            dict(step=4,action="列出Q0~Q9物料",check="确认数量",ref="P1-1")])))
        self.assertNotIn("ref",got[3])

    def test_recap_uses_only_known_steps(self):
        req=c.prepare(self.b,1,dict(q="回顾两步",step=6,done=0,version="",
                          history=[dict(step=i,q="模拟问题",a="找资料",version="") for i in (5,6)]))
        result=c.evaluate(req,"bad response")
        self.assertIn("准备烧录、验证效果",result["answer"])
        self.assertEqual(result["kind"],"local")
