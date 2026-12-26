"""Offline contract tests for the official, opt-in wizard companion."""
import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.providers import companion44 as c
from src.ui.workshop import Bridge


class DialogueTests(unittest.TestCase):
    def setUp(self):
        self.lib = SimpleNamespace(blocks={
            'P1': '复刻时留意两个版本的程序与外壳文件。\n主控 AT32F421F8P7 有独立版本。',
            'P2': '两个板子需要分别核对 BOM。',
            'S1': '私人补充文字', 'Pnew1': '本地文件路径',
            'A3': '附件与照片', 'E1': '私有工程', 'F7': '本地镜像',
        })
        self.bridge = SimpleNamespace(
            state={'id':1, 'busy':False, 'url':'https://oshwhub.com'+c.MATRIX_PATH, 'hasBoard':False},
            _snapshot=('8x8点阵桌搭',self.lib,'无关内容','旧预览'))
        self.raw = dict(q='只知道文件名，能确认固件版本吗？', step=5, done=0, phase=0, version='M412',history=[])
        self.model = dict(answer='目前不能确定版本。',action='对照原文中的版本说明。',follow='是否有明确对应的版本记录？',ref='P1-1')

    def req(self):
        return c.prepare(self.bridge,1,self.raw)

    def output(self,**overrides):
        return c.evaluate(self.req(),json.dumps({**self.model,**overrides},ensure_ascii=False))

    @patch('src.providers.deep42.completion')
    def test_checked_snapshot_before_request(self,network):
        preview=Bridge.companion44(self.bridge,1,self.raw,'')['preview']
        network.assert_not_called()
        for word in ['私人补充文字','旧预览','无关内容','本地文件路径','附件与照片','私有工程','本地镜像']:
            self.assertNotIn(word,preview)
        self.lib.blocks['P1']='正文已变，保留原报告'
        self.assertIn('error',Bridge.companion44(self.bridge,1,self.raw,preview))
        network.assert_not_called()

    @patch('src.providers.deep42.completion')
    def test_single_request_with_user_confirmation(self,network):
        request=self.req()
        network.return_value={'choices':[{'message':{'content':json.dumps(self.model)}}],'usage':{'total_tokens':360}}
        result=Bridge.companion44(self.bridge,1,self.raw,request.prompt)
        network.assert_called_once_with(request.prompt,700)
        self.assertEqual(result['tokens'],360)
        self.assertEqual(result['reply']['kind'],'reference')
        self.assertIn('留意两个版本',result['reply']['citation'])
        self.assertEqual(self.bridge.state['id'],1)

    @patch('src.providers.deep42.completion')
    def test_reject_unusable_inputs_before_network(self,network):
        for item in ['D:/private/secret.txt','我邮箱是 user@example.org','https://example.org','sk-'+'demo'*9,'密码：12345','','x'*481]:
            with self.subTest(item=item[:2]):
                self.assertIn('error',Bridge.companion44(self.bridge,1,dict(self.raw,q=item),''))
        for key,value in [('done',True),('step',7),('phase',4),('version','wrong'),('history',[{}]*4)]:
            self.assertIn('error',Bridge.companion44(self.bridge,1,dict(self.raw,**{key:value}),''))
        self.assertIn('error',Bridge.companion44(self.bridge,2,self.raw,''))
        self.bridge.state['busy']=True
        self.assertIn('error',Bridge.companion44(self.bridge,1,self.raw,''))
        network.assert_not_called()

    @patch('src.providers.deep42.completion')
    def test_change_project_in_flight(self,network):
        def late(*args):
            self.bridge.state['id']=2
            return {}
        network.side_effect=late
        self.assertIn('error',Bridge.companion44(self.bridge,1,self.raw,self.req().prompt))

    @patch('src.providers.deep42.completion')
    def test_alarm_is_local(self,network):
        r=Bridge.companion44(self.bridge,1,dict(self.raw,q='我看见电池鼓包和冒烟'),'')
        self.assertEqual(r['local']['kind'],'local')
        network.assert_not_called()

    def test_versioned_progress(self):
        self.raw.update(step=1, done=0, phase=2, history=[{'step':5,'version':'M412','q':'我已核对文件名，没有版本依据','a':'查找发布说明。'}])
        req=self.req()
        self.assertIn('我已核对文件名',req.prompt)
        self.assertIn('预习',req.prompt)
        self.assertIn('HEX',c.fallback(req,'资料不全')['action'])
        self.raw['version']='F421'
        with self.assertRaises(c.InputIssue):self.req()

    def test_question_is_not_a_compatibility_claim(self):
        self.assertEqual(self.output(action='询问作者旧程序是否适用于当前版本。')['kind'],'reference')
        self.assertEqual(self.output(answer='旧版程序就是正确的，直接用。')['kind'],'local')
        self.assertEqual(self.output(answer='旧的 HEX 适配 M412。')['kind'],'local')
        self.assertEqual(self.output(answer='这是 F421 的板！')['kind'],'local')
        self.assertEqual(self.output(answer='旧程序没有证据，不能确定是否适用。')['kind'],'reference')

    def test_old_firmware_evidence_gaps_and_labels(self):
        for text in ("第6步缺的是旧HEX与M412程序的对应依据。", "尚缺旧程序对应的板版说明。", "核对作者有无直接写出旧程序的归属。"):
            with self.subTest(text=text):
                self.assertEqual(self.output(answer=text)["kind"],"reference")
        for text in ("旧文件对应 AT32M412。", "未标型号的程序属于当前主板。", "旧程序就是当前版本的固件。"):
            with self.subTest(text=text):
                self.assertEqual(self.output(answer=text)["kind"],"local")

    def test_selected_author_lines_exclude_cross_revision_and_headings(self):
        self.lib.blocks["P3"]="功能照片：\
M412 与 F421 都在这个项目。\
M412 主板单独说明。"
        source = " ".join(self.req().lines.values())
        self.assertNotIn("F421",source)
        self.assertNotIn("功能照片",source)
        self.assertIn("主板单独说明",source)

    def test_discard_unsupported_instructions_or_citations(self):
        for prop in [dict(ref='P1-999'),dict(ref=[]),dict(answer=''),dict(action='立即上电'),dict(action='短接两脚'),dict(action='用 GPIO34'),dict(action='直接刷写文件'),dict(action='加载 demo.hex')]:
            with self.subTest(prop=prop):
                self.assertEqual(self.output(**prop)['kind'],'local')
        self.assertEqual(c.evaluate(self.req(),'not JSON')['kind'],'local')
        self.assertEqual(self.output(ref='')['kind'],'question')

    @patch('src.providers.deep42.completion')
    def test_provider_error_is_not_exposed(self,network):
        network.side_effect=RuntimeError('private detail')
        error=Bridge.companion44(self.bridge,1,self.raw,self.req().prompt)['error']
        self.assertNotIn('private',error)

    def test_public_hex_index_is_before_revision_filter(self):
        self.lib.blocks.update(P5="旧程序.hex\n新版_F421.hex\n旧程序.hex\nC:/local/secret.hex", Pnew7="private.hex")
        r = self.req()
        self.assertEqual(c.firmware_files(self.lib),["旧程序.hex","新版_F421.hex"])
        self.assertEqual(r.file_count,2)
        self.assertNotIn("新版_F421.hex",str(r.lines))
        self.assertNotIn("private.hex",r.prompt)
        self.assertEqual(self.output(answer="目录只显示一个主控程序文件。")["kind"],"local")

    def test_local_issue_does_not_become_validated_plan(self):
        self.raw.update(step=6,phase=1,q="只有前两行亮")
        r = c.fallback(self.req(),"尚未核实")
        self.assertIn("位置",r["action"])
        self.assertEqual(r["kind"],"local")
        self.assertEqual(self.output(action="短接引脚。")["kind"],"local")

    def test_repeat_action_and_wrong_quote_are_not_author_evidence(self):
        self.raw.update(history=[dict(step=5,version="M412",q="提出过的问题。",a="对照原文中的版本说明。")])
        self.assertEqual(self.output()["kind"],"local")
        self.assertEqual(self.output(ref="P1-2",action="核对原版板号。")["kind"],"local")

    def test_generic_article_without_matrix_data(self):
        self.bridge.state['url']='https://oshwhub.com/demo/other'
        self.raw.update(version='',step=4)
        self.lib.blocks={'P1':'双面板装配时留意标记。'}
        self.assertNotIn('M412',self.req().prompt)
        self.assertNotIn('F421',self.req().prompt)
        self.lib.blocks={'S1':'用户输入'}
        with self.assertRaises(c.InputIssue):self.req()


    def test_case_is_not_release_information(self):
        self.raw.update(version="F421")
        self.lib.blocks["P3"]="外壳_PCB_F421_V1.0.STL"
        self.assertNotIn("V1.0",self.req().prompt)
        r=self.output(follow="是不是 F421主板V1.0？")
        self.assertEqual(r["kind"],"local")
        self.assertIn("版号",r["answer"])

    def test_spreadsheet_name_alone_does_not_prove_contents(self):
        self.raw.update(step=3,q="灯珠还要数一次吗？")
        r=self.output(answer="辅料表只列通用辅料。",ref="P2-3")
        self.assertEqual(r["kind"],"local")
        self.assertIn("去重",r["action"])

    def test_visible_joints_do_not_exclude_bottom_shorts(self):
        self.raw.update(step=4,q="表面没看到问题。")
        self.assertEqual(self.output(answer="看不到连锡就能排除短路。")["kind"],"local")
        self.assertNotEqual(self.output(answer="仅凭照片无法排除短路。")["kind"],"local")
        self.lib.blocks["P3"]="传感器实现方向识别功能。"
        self.assertFalse(self.output(ref="P3-4")["citation"])


    @patch("src.providers.deep42.completion")
    def test_no_smoke_does_not_cancel_other_hazards(self, network):
        req=dict(self.raw,step=6,q="没有冒烟，只有前两行亮。")
        self.assertIn("preview",c.exchange(self.bridge,1,req,""))
        req["q"]="没有冒烟，但电池鼓包了。"
        self.assertIn("local",c.exchange(self.bridge,1,req,""))
        network.assert_not_called()


class GuidedEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.lib=SimpleNamespace(blocks={
            "P1":"作者描述的像素桌搭与功能演示。\n所选型号 AT32F421F8P7。\n主板和灯板各自对应一份BOM。\n辅料BOM.xlsx\n焊完加速度计检查桥连。\n程序_AT32F421.hex\n显示代码雨效果。",
            "P2":"比较 M412 和 F421 的区别。\nM412 旧板。\n原始作者公开文字。",
            "Pnew1":"这是用户笔记", "M1":"本地表", "A1":"附件内容",
        })
        self.bridge=SimpleNamespace(state={'id':7,'busy':False},_snapshot=('桌搭',self.lib))
        self.args=c.deep42.prepare(self.bridge,7,'F421',[0,0,-1,0])
        self.rows=[dict(title=f"第{i}步：{title}",action="查看作者说明和器件方向。",check="确认已核对方向。",id=f"[P1-{i}]") for i,title in enumerate(c.TITLES,1)]

    def cards(self):
        return c.deep42.evaluate(self.args,json.dumps({"steps":self.rows},ensure_ascii=False))

    def test_untrusted_new_material_not_in_guide(self):
        text=c.deep42._make_prompt(*self.args)
        for item in ["M412","用户笔记","本地表","附件内容"]:
            self.assertNotIn(item,text)

    def test_brackets_and_numbered_titles_do_not_lose_valid_sources(self):
        result,_=self.cards()
        self.assertEqual(sum(bool(t) for t in result),7)
        self.assertIn("仅列为候选",result[5]["action"])
        self.assertIn("程序_AT32F421.hex",result[5]["source"])

    def test_dont_invent_missing_attachments_or_issue_actions(self):
        self.rows[3]["action"]="查看附件中的两份BOM。"
        self.rows[4]["action"]="按图进行补焊与拖焊。"
        self.rows[5]["id"]="P1-99"
        self.rows[6]["action"]="直接上电。"
        valid,_=self.cards()
        self.assertEqual([i for i,r in enumerate(valid) if not r],[3,4,5,6])

    def test_wrong_version_duplicate_and_invalid_citations(self):
        self.rows[0]['id']='[P1-1] / [P1-2]'
        self.rows[1]['action']='核对 M412。'
        self.rows.append(dict(self.rows[2]))
        self.rows[5]['id']='P1-1'
        valid,_=self.cards()
        self.assertEqual([i for i,r in enumerate(valid) if not r],[0,1,2,5])

    def test_case_or_chip_reference_cannot_certify_the_program(self):
        self.rows[5]["id"]="P1-2"
        valid,_=self.cards()
        self.assertIsNone(valid[5])
        self.lib.blocks["P1"]=self.lib.blocks["P1"].replace("程序_AT32F421.hex","外壳_有程序孔_AT32F421.STL")
        self.args=c.deep42.prepare(self.bridge,7,'F421')
        self.rows[5]["id"]="P1-6"
        valid,_=self.cards()
        self.assertIsNone(valid[5])

    def test_m412_program_has_its_own_gap(self):
        self.args=c.deep42.prepare(self.bridge,7,'M412')
        valid,gaps=self.cards()
        self.assertIsNone(valid[5])
        self.assertIn('旧 HEX',gaps[5])

    @patch("src.providers.deep42.completion")
    def test_preview_invalidated_by_changed_input(self,network):
        preview=Bridge.deep42(self.bridge,7,'F421','',[1,0,-1,0])['preview']
        self.lib.blocks["P1"]="作者资料更新后需要再次预览。"
        self.assertIn('error',Bridge.deep42(self.bridge,7,'F421',preview,[1,0,-1,0]))
        network.assert_not_called()

    def test_dedicated_slots(self):
        slots={title:{k:v for k,v in row.items() if k!='title'} for title,row in zip(c.TITLES,self.rows)}
        text=json.dumps(slots,ensure_ascii=False)
        cards,_=c.deep42.evaluate(self.args,text)
        self.assertTrue(all(cards))
        self.assertIn("仅列为候选",cards[5]['action'])
        duplicate='{"认清项目":{"id":"P1-2"},'+text[1:]
        cards,_=c.deep42.evaluate(self.args,duplicate)
        self.assertIsNone(cards[0])
        self.assertTrue(all(cards[1:]))

    def test_dont_reassign_a_conflicting_key(self):
        response={"认清项目":dict(self.rows[1],title="打开设计图")}
        self.assertEqual(c.deep42._rows(json.dumps(response)),[])
        self.assertEqual(c.deep42._rows(None),[])

    def test_index_only_original_lines(self):
        self.lib.blocks.update(Pnew1="未公开的型号 AT32M412E8P7", M1="主控程序_AT32F421_秘密.hex",P3="复刻时注意区分不同版本的程序和外壳文件！\nAT32M412E8P7 主板。\n有两个板子，对应两个BOM，注意不要遗漏了\n焊接加速度传感器的时候要注意不要短路，烙铁拖焊。")
        idx=c.deep42.author_indexes(self.lib,"https://oshwhub.com"+c.MATRIX_PATH)
        self.assertNotIn("秘密",str(idx))
        self.assertNotIn("未公开",str(idx))
        self.assertNotIn("烙铁",str(idx))
        self.assertIn("区分",idx['localSources44']['M412'][5]['quote'])
        self.assertIn("AT32F421",idx['localSources44']['F421'][5]['quote'])
        self.assertEqual(c.deep42.author_indexes(self.lib,'https://oshwhub.com/other/other'),{})

    def test_functional_orientation_is_not_an_assembly_warning(self):
        rows={"P1-1":"用三轴加速度传感器SC7A20HTR实现了方向识别功能",
              "P1-2":"有两个板子，对应两个BOM，注意不要遗漏了",
              "P1-3":"辅料BOM.xlsx",
              "P1-4":"焊接加速度传感器的时候要注意不要短路，焊完用烙铁拖焊。"}
        hints=c.deep42._anchors(rows,'M412')
        self.assertEqual(hints[3]["id"],"P1-3")
        self.assertEqual(hints[2]["id"],"P1-2")
        self.assertEqual(hints[4],dict(id="P1-4",quote="焊接加速度传感器的时候要注意不要短路"))
        self.assertIsNone(c.deep42._anchors({"P1-1":rows["P1-1"]},"F421")[4])
        self.lib.blocks["P1"]=self.lib.blocks["P1"].replace("焊完加速度计检查桥连。",rows["P1-1"]).replace("显示代码雨效果。","所有功能")
        self.args=c.deep42.prepare(self.bridge,7,'F421')
        result,_=self.cards()
        self.assertFalse(result[4])
        self.assertFalse(result[6])

    def test_hints_match_the_numbering_of_the_redacted_prompt(self):
        self.lib.blocks["P1"]="M412 是其他版本。\n"+self.lib.blocks["P1"]
        args=c.deep42.prepare(self.bridge,7,"F421")
        text=c.deep42._make_prompt(*args)
        slots=json.loads(next(t for t in text.splitlines() if t.startswith('{"认清项目"')))
        for i,title in enumerate(c.TITLES,1):
            self.assertEqual(slots[title]["id"],"P1-"+str(i))
        self.assertNotIn("其他版本。",args[1]["P1"])

    def test_solder_quote_stops_before_rework_advice(self):
        self.lib.blocks["P1"]=self.lib.blocks["P1"].replace("检查桥连。","检查桥连，焊完用烙铁拖焊。")
        self.args=c.deep42.prepare(self.bridge,7,'F421')
        result,_=self.cards()
        self.assertIn("桥连",result[4]["source"])
        self.assertNotIn("烙铁",result[4]["source"])

    def test_warn_about_hidden_joints_when_mentioned(self):
        self.lib.blocks['P3']='麦克风是BGA封装，加速度传感器是LGA封装。'
        self.assertTrue(c.deep42.author_indexes(self.lib,"https://oshwhub.com"+c.MATRIX_PATH)['hiddenPads44'])
        self.rows[4]['check']='目测无短路。'
        valid,_=self.cards()
        self.assertIn('不能凭外观',valid[4]['check'])
