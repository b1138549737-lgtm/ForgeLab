"""No network or physical PCB. Simulated feedback for the 8x8 display wizard."""
import unittest
import json
from types import SimpleNamespace
from unittest.mock import patch
from src.providers import diagnostics44 as d
from src.providers import companion44 as c


class DisplayTests(unittest.TestCase):
    text = '模拟反馈，前两行正常，第3到8行整行不亮。切换画面后位置固定。'

    def row(self, text=None, step=6):
        return {"步骤":c.TITLES[step],"用户":text or self.text,"上一条建议":"已知行选信号。"}

    def trace(self,q=None,**options):
        return d.display_trace(options.get('step',6),q or self.text,options.get('history',[]),
                               options.get('has_board',False),options.get('linked',False))

    def reply(self, text='对照照片寻找板面参照。', citation='请用正面丝印作为位号图参照。'):
        return dict(kind='reference',answer='还不能确认原因。',action=text,follow='原图有标注吗？',citation=citation)

    def test_range_and_units(self):
        for word,expected in [('第3到8行整行不亮','第3至8行（共6行）'),('第二列至第五列全灭','第2至5列（共4列）'),('4-6行都不亮','第4至6行（共3行）')]:
            self.assertEqual(d.grid_span(word),expected)
        for word in ['第2行到8列不亮','第3至第8行正常','第8到1行异常','13到8行不亮','第4至6列没有异常','第3到9行不亮']:
            self.assertFalse(d.grid_span(word),word)

    def test_user_report_is_not_an_electrical_net(self):
        trace=self.trace()
        self.assertEqual((trace['mode'],trace['target'],trace['simulated']),('drawing',1,True))
        self.assertIn("共6行",trace["observed"])
        for line in ['查看这六行的行选信号。','查第3—8行八条不亮行。','这6行是不是共用一个行网络？','这说明与内容无关。','是数据链先坏了。','从 LED36 开始查。']:
            self.assertEqual(d.protect_reply(trace,self.reply(line))['kind'],'local',line)

    def test_author_quote_cannot_be_used_out_of_context(self):
        for bad in ['图6，装上灯板并在四周刷上胶水，一定要对齐。','灯珠是电池直接供电的。','有两份BOM。']:
            result=d.protect_reply(self.trace(),self.reply(citation=bad))
            self.assertEqual((result['kind'],result['citation']),('question',''))
        self.assertEqual(d.protect_reply(self.trace(),self.reply())['kind'],'reference')

    def test_comparison_only_once(self):
        trace=self.trace('我没有实际设备，先模拟，有一些不亮。')
        self.assertEqual(trace['mode'],'compare')
        trace=self.trace('刚才画面位置固定。',history=[self.row('显示异常。')])
        self.assertEqual(d.protect_reply(trace,self.reply("换一个模式，看异常是否移动。"))['kind'],'local')

    def test_follow_the_display_instead_of_assuming_wiring(self):
        moved=self.trace('第三行不亮，位置跟着移动。')
        self.assertEqual((moved['mode'],moved['target']),('content',6))
        fixed=self.trace(has_board=True)
        self.assertEqual((fixed['mode'],fixed['target']),('orientation',4))
        missing=self.trace('只有正面图，找不到板图。',history=[self.row()],has_board=True)
        self.assertEqual(missing['mode'],'drawing')
        missing=self.trace('没有找到灯板的 PCB 位号图。',history=[self.row()],has_board=True)
        self.assertEqual(missing['mode'],'drawing')

    def test_orientation_and_newly_obtained_figure(self):
        before=self.row('现在有了灯板位号图，但不确定朝向。',1)
        t=self.trace(before["用户"],step=1,history=[self.row()],linked=True)
        self.assertEqual(t['mode'],'orientation')
        t=self.trace('现在已经确认了方向。',step=4,history=[self.row(),before],linked=True)
        self.assertEqual(t['mode'],'designators')
        self.assertEqual(t['origin'],6)
        self.assertIn("共6行",t["observed"])

    def test_unrelated_question_does_not_reopen_case(self):
        self.assertIsNone(self.trace('当前这个主板用哪份程序？',step=5,history=[self.row()]))
        self.assertIsNone(self.trace('另一个问题，帮我找下载器。',history=[self.row()]))
        self.assertIsNone(self.trace('界面上的按钮在哪里？',history=[]))

    def test_user_correction_drops_stale_position(self):
        trace=self.trace('更正，第2至4列不亮，位置不固定。',history=[self.row()])
        self.assertEqual(trace["mode"],"content")
        self.assertIn("共3列",trace["observed"])
        self.assertNotIn("共6行",trace["observed"])
        real=self.trace("这次是实测，整个屏幕不亮。",history=[self.row()])
        self.assertFalse(real['simulated'])
        self.assertNotIn('共6行',real['observed'])

    def test_chat_history_is_not_observed_hardware(self):
        trace=self.trace("下一步呢？",history=[self.row('只是了解功能。')])
        self.assertIsNone(trace)
        t=self.trace("如何找到位号图？",step=1,history=[self.row()],linked=True)
        self.assertEqual(t["mode"],"drawing")

    @patch('src.providers.deep42.completion')
    def test_real_request_boundary(self,mock):
        b=SimpleNamespace(state=dict(id=3,url='https://oshwhub.com'+c.MATRIX_PATH),
                          _snapshot=('矩阵桌搭',SimpleNamespace(blocks={'P1':'共用灯板要看位号图。','Pnew1':'测试补充不得入云'})))
        raw=dict(step=6,version='F421',q=self.text,done=0)
        preview=c.exchange(b,3,raw,'')['preview']
        self.assertNotIn('测试补充不得入云',preview)
        self.assertIn('共6行',preview)
        mock.assert_not_called()
        reply=self.reply("先确认行选。")
        reply['ref']='P1-1'
        mock.return_value=dict(choices=[dict(message=dict(content=json.dumps(reply)))])
        result=c.exchange(b,3,raw,preview)["reply"]
        self.assertEqual(result["kind"],"local")
        self.assertNotIn("行选",result["action"])
        self.assertEqual(result["trace"]["target"],1)

    @patch('src.providers.deep42.completion')
    def test_physical_alarm_stays_local(self,mock):
        b=SimpleNamespace(state=dict(id=3,url='https://oshwhub.com'+c.MATRIX_PATH),
                          _snapshot=('矩阵桌搭',SimpleNamespace(blocks={'P1':'共用灯板要看位号图。'})))
        raw=dict(step=6,version='F421',q='灯板不亮而且冒烟了。',done=0)
        r=c.exchange(b,3,raw,'')
        self.assertIn('local',r)
        self.assertNotIn('trace',r['local'])
        self.assertNotIn('preview',r)
        mock.assert_not_called()

    def test_split_observations_survive_three_message_window(self):
        first=self.trace("模拟，只有前两行亮，第3到8行不亮。")
        turns=[self.row("后来切换了两种画面，位置固定。")]
        def advance(q,prior,step):
            result=d.display_trace(step,q,turns[-3:],False,True,prior["snapshot"])
            turns.append(self.row(q,step))
            return result
        trace=advance("后来切换了两种画面，位置固定。",first,6)
        self.assertEqual(trace["mode"],"drawing")
        trace=advance("拿到了位号图，但不确定朝向。",trace,1)
        trace=advance("我已经确认了方向。",trace,4)
        for n in range(5):
            trace=advance("我正在对照资料，下一步是什么？",trace,4)
            self.assertTrue(trace["simulated"])
            self.assertIn("共6行",trace["observed"])
            self.assertEqual(trace["mode"],"designators")
        changed=advance("更正，第1到2列不亮，位置不固定。",trace,6)
        self.assertIn("共2列",changed["observed"])
        self.assertEqual(changed["mode"],"content")
        real=advance("这次是实测，屏幕全黑。",trace,6)
        self.assertFalse(real["simulated"])
        self.assertNotIn("共6行",real["observed"])

    def test_checkpoint_cannot_inject_free_text_or_cross_versions(self):
        source=self.trace()["snapshot"]
        self.assertIsNone(d._observation(dict(source,span="第3至8行（共8行）")))
        self.assertIsNone(d._observation(dict(source,span="一段私有文字")))
        self.assertIsNone(d._observation(dict(source,drawing=1)))
        self.assertIsNone(d._observation(dict(source,extra="不可外发")))
        b=SimpleNamespace(state=dict(id=3,url="https://oshwhub.com"+c.MATRIX_PATH),
                          _snapshot=("矩阵桌搭",SimpleNamespace(blocks={"P1":"共用灯板要看位号图。"})))
        raw=dict(step=6,version="F421",q="接下来核对哪里？",done=0,
                 history=[dict(step=6,version="F421",q="只有正面照片。",a="先核对位置。")],
                 displayObservation=source,observationVersion="M412",followDisplay=True)
        self.assertIsNone(c.prepare(b,3,raw).trace)
        req=c.prepare(b,3,dict(raw,observationVersion="F421"))
        self.assertTrue(req.trace["simulated"])
        self.assertIn("共6行",req.prompt)
        self.assertNotIn("snapshot",req.prompt)
        self.assertIsNone(c.prepare(b,3,dict(raw,history=[],observationVersion="F421")).trace)
        self.assertIsNone(c.prepare(b,3,dict(raw,followDisplay=False,observationVersion="F421")).trace)

    def test_separate_display_problem_does_not_inherit_previous_range(self):
        old=self.trace()
        new=d.display_trace(6,"另一个问题，现在只有一列亮。",[self.row()],False,True,old["snapshot"])
        self.assertEqual(new["mode"],"compare")
        self.assertNotIn("共6行",new["observed"])

    def test_eight_by_eight_display_has_no_ninth_row(self):
        trace=self.trace("模拟，第3到8行整行不亮，异常位置固定。我已确认了方向。",has_board=True)
        self.assertEqual(trace['boundary'],"第2行和第3行")
        for invented in ("异常第2、3、8、9行边缘", "第8行与第9行", "第九列", "第0行", "第十列", "第2、9、5行", "第8-10行", "第9排", "第8行与第1行"):
            r=d.protect_reply(trace,self.reply("记录"+invented+"的位号。"))
            self.assertEqual(r['kind'],"local",invented)
            self.assertIn("第2行和第3行",r["action"])
        for okay in ("第2行和第3行","一共六行","拍一张8×8屏幕的照片","有64颗灯珠"):
            self.assertFalse(d.outside_matrix(okay),okay)

    def test_matrix_edges_for_each_span(self):
        for unit in ('行','列'):
            for a in range(1,9):
                for b in range(a,9):
                    span=d.grid_span(f"第{a}到第{b}{unit}不亮")
                    edges=d._edge_labels(span)
                    self.assertEqual(len(edges),int(a>1)+int(b<8))
                    for pair in edges:
                        self.assertFalse(d.outside_matrix(pair))
                        self.assertIn(unit,pair)
        self.assertEqual(d._edge_labels(d.grid_span("第1至6列不亮")),["第6列和第7列"])

    def test_whole_dark_screen_has_no_internal_boundary(self):
        trace=self.trace("第1到8行都不亮，位置固定，已经确认了方向。",has_board=True)
        self.assertEqual(trace["mode"],"whole")
        self.assertFalse(trace["boundary"])
        self.assertEqual(d.protect_reply(trace,self.reply("指出边界两侧的位号。"))["kind"],"local")

    def test_orientation_must_precede_position_mapping(self):
        trace=self.trace(has_board=True)
        result=d.protect_reply(trace,self.reply("在灯板PCB位号图上只看第3到8行覆盖的区域，记下位号。"))
        self.assertEqual(result["kind"],"local")
        self.assertIn("对齐",result["action"])
        self.assertEqual(self.trace("第1到8行都不亮，位置固定。")["mode"],"whole")

    def test_unaligned_screen_rejects_invented_lamp_position(self):
        trace=self.trace(has_board=True)
        good=self.reply("先拿两个不对称标记对齐方向。")
        self.assertNotEqual(d.protect_reply(trace,good)["kind"],"local")
        for hint in ("灯板第3行最左侧灯珠的位号是几号？","方向固定后，抄下第三行的首位灯珠。","打开板图核对 LED7 的引脚。","在方向标记旁看最右的灯珠。","记录异常区域第一颗灯的位号。"):
            bad=dict(good,follow=hint)
            guarded=d.protect_reply(trace,bad)
            self.assertEqual(guarded["kind"],"local",hint)
            self.assertIn("两个",guarded["action"])
            self.assertIn("正反",guarded["action"])

    def test_compare_same_side_with_drawing(self):
        trace=self.trace(has_board=True)
        for hint in ("请在灯板正反面同一板面各找出两个共同方向参照。","灯板正反面是否已有同一板面的照片？"):
            guarded=d.protect_reply(trace,self.reply(hint))
            self.assertEqual(guarded["kind"],"local")
            self.assertIn("灯珠面照片和同版顶视图",guarded["action"])
        good=self.reply("先确定正反面，再比对灯珠面照片和图纸上的两处标记。")
        self.assertNotEqual(d.protect_reply(trace,good)["kind"],"local")

    def test_spatial_pairs_must_stay_across_one_boundary(self):
        for span,same,wrong in (("第3到8行","同一列","同一行"),("第3到8列","同一行","同一列")):
            trace=self.trace(span+"不亮，位置固定。已经确认了方向。",has_board=True)
            self.assertIn(same,trace["action"])
            for bad in ("记录第2行最右、第3行最左两个灯珠。","看左边与右边的灯珠。","沿"+wrong+"各找一个位置。","查看两个对角。","方向另属方向识别。"):
                got=d.protect_reply(trace,self.reply(bad))
                self.assertEqual(got["kind"],"local",bad)
                self.assertIn(same,got["action"])
            self.assertNotEqual(d.protect_reply(trace,self.reply("核对"+same+"两个相邻的位置。"))["kind"],"local")

    def test_how_to_find_a_net_after_an_unsupported_claim(self):
        trace=self.trace("第3到8行不亮，位置固定，已确认了方向。",has_board=True)
        r=d.protect_reply(trace,self.reply("查最左和最右端。"))
        self.assertEqual(r["kind"],"local")
        got=d.clarify_network("分不清位号和网络名",trace,r)
        self.assertIn("搜索第一个位号",got["action"])
        self.assertIn("不一定直接相连",got["answer"])
        self.assertIs(d.clarify_network("别的问题",trace,r),r)
        self.assertIs(d.clarify_network("怎么查网络",self.trace(),r),r)

    def test_fixed_area_does_not_exclude_software(self):
        r=self.reply()
        r.update(answer="换画面后异常仍固定，已说明内容不决定范围。")
        got=d.protect_reply(self.trace(),r)
        self.assertEqual(got["kind"],"local")
        self.assertIn("仍不能排除",got["answer"])
