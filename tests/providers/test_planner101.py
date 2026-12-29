"""Planner and public metadata checks. No network, saved projects or credentials."""
import json
import unittest
from contextlib import asynccontextmanager
from importlib.util import find_spec
from types import SimpleNamespace as NS
from unittest.mock import Mock, patch

from src.providers import companion44, context98, planner83 as planner, workspace100 as workspace

requires_agent = unittest.skipUnless(find_spec('pydantic_ai'), 'optional agent dependencies')


class Planner101Tests(unittest.TestCase):
    def setUp(self):
        self.req = NS(matrix=False, trace=None, step=5, question='没有源码怎么办？',
                      prompt='rules\n{}', lines={'P1-1':'采用光电开关测转速。'})
        self.raw = dict(plan83=True,tree84=True,done=1,vendor='deepseek',
                        progress98={},workspace100=['program'])
        self.plan = planner.CoachPlan(area='firmware',then='project',focus='collect',
                                      branch='',cite='',evidence='',author_id='',
                                      reason='当前没有可供核版的内容。',
                                      move='请核对作者的程序发布说明。',observe='有没有提到适用板名？')
        self.reads = {'progress','firmware','project'}

    def state(self, question=''):
        if question:
            self.req.question = question
        return planner.preview(self.req,self.raw)[1]

    def add_boards(self):
        boards=['甲板','乙板','丙板']
        ev=dict(board66=boards[0],fingerprint57='fixture',
                links57=[{'ref':'J4'},{'ref':'R1'}],view59={'pads':{'J4':[1],'R1':[1]}},
                groups61=[{'valid':True},{'valid':True},{'valid':False}])
        parts=[dict(board=b,ref='J4',model=m,side='顶面') for b,m in zip(boards,['AC-4','BC-4'])]
        self.raw.update(done=3,material46=dict(evidence=ev),workspace100=['pin','stock'],
                        progress98=dict(parts=parts,stock=1,stockTotal=2,joints=1,tickTotal=1,failed=0),
                        branches84=[dict(board=b) for b in boards])
        self.req.step=3

    def test_firmware_blocker_precedes_unrelated_progress(self):
        for q in ['找不到程序','没有源码怎么办','帮我查固件','源码从哪里下载','我编译失败了','附件在哪？']:
            with self.subTest(q=q):
                state=self.state(q)
                self.assertEqual(state['首步可选'],['firmware'])
                self.assertIn('公开补查',state)
                self.assertEqual(state['必查'],[])
        self.req.step=0
        self.assertNotIn('公开补查',self.state('没找到固件'))
        self.req.step=5
        self.assertNotIn('公开补查',self.state('请帮我找工程原理图'))
        self.req.question='编译失败，芯片严重过热，下一步？'
        self.assertIsNone(planner.preview(self.req,self.raw))

    def test_lookup_remains_explicitly_scoped(self):
        for q in ['只用本地','不用联网','禁止下载','不要查找','别再补查','不要访问原页','仅回答','离线']:
            with self.subTest(q=q):
                self.assertNotIn('公开补查',self.state(q+'，没有源码怎么办？'))
        self.raw['library84']={'attachments':['archive.zip · 已读取'],'source':['controller.c L9 · GPIOA']}
        state=self.state('还缺哪些程序资料？')
        self.assertNotIn('公开补查',state)
        self.assertCountEqual(state['必查'],['attachments','source'])
        self.raw['library84']['source']=[]
        self.assertEqual(self.state()['必查'],['attachments'])

    def test_checked_preview_and_no_background_download(self):
        lib = NS(blocks={'P1':'采用光电开关测转速。'})
        bridge=NS(state={'id':3,'url':'https://oshwhub.com/example/project'},_snapshot=('计数器',lib))
        raw=dict(self.raw,q='没有源码怎么办？',step=5)
        with patch.object(workspace,'lookup') as lookup,patch.object(planner,'execute') as execute:
            msg=companion44.exchange(bridge,3,raw,'')['preview']
            self.assertIn('公开补查',msg)
            raw['q']='不要联网，没有源码怎么办？'
            with self.assertRaises(companion44.InputIssue):
                companion44.exchange(bridge,3,raw,msg)
            execute.assert_not_called()
            lookup.assert_not_called()

    def test_reject_late_answer_after_progress_change(self):
        self.add_boards()
        lib=NS(blocks={'P1':'使用光电传感器。'})
        bridge=NS(state={'id':4,'url':'https://oshwhub.com/example/project'},_snapshot=('计数器',lib))
        raw=dict(self.raw,q='下一步怎么核对物料？',step=3)
        def late_response(state):
            raw['progress98']['stock']=2
            return dict(reply={'answer':'过期答复'})
        msg=companion44.exchange(bridge,4,raw,'')['preview']
        with patch.object(planner,'execute',side_effect=late_response) as execute:
            with self.assertRaisesRegex(companion44.InputIssue,'旧规划已丢弃'):
                companion44.exchange(bridge,4,raw,msg)
            execute.assert_called_once()

    def test_follow_up_uses_only_latest_explicit_topic(self):
        row={'用户':'如何找固件？','上一条建议':self.plan.move}
        self.req.prompt='x\n'+json.dumps({'历史对话（不作工程证明）':[row]})
        self.req.step=3
        self.raw.update(phase=2,followPlan83=True)
        state=self.state('试过了，还是没找到')
        self.assertEqual(state['首步可选'],['firmware'])
        self.assertNotIn('公开补查',state)
        self.assertIn('上次',planner.validate(self.plan,state,self.reads))
        self.assertIsNone(planner.validate(self.plan.model_copy(update={'move':'请向作者确认目标板是否需要程序。'}),state,self.reads))
        self.assertEqual(self.state('还是找不到原理图')['首步可选'],['board'])
        self.assertFalse(context98.reference('V2 版本的固件一样吗？',[{'用户':'看下 J4'}]))

    def test_progress_excludes_uncheckable_rows_and_rejects_invalid_counts(self):
        self.add_boards()
        card=self.state('还缺什么物料？')['现场进度']
        self.assertEqual([card[k] for k in ('物料总组数','可勾选组数','备料勾选组数','未勾选组数')],[3,2,1,1])
        self.assertEqual(card['可确认焊接位号数'],1)
        self.raw['progress98'].update(stockTotal=False,tickTotal=99)
        card=self.state()['现场进度']
        self.assertNotIn('未勾选组数',card)
        self.assertIsNone(card['已标记焊接位号数'])
        self.raw['progress98'].update(stockTotal=0,tickTotal=0,stock=0,joints=0)
        card=self.state()['现场进度']
        self.assertEqual(card['未勾选组数'],0)

    def test_progress_counts_cannot_be_borrowed_from_other_fields(self):
        self.add_boards()
        state=self.state('下一步怎么核对物料？')
        plan=self.plan.model_copy(update=dict(area='bom',then='board',move='先对照物料表。'))
        reads={'progress','bom','board'}
        for text in ['已勾选2组。','可勾选3组。','已勾选1/3组。','已标记焊接2个位号。','物料已全部勾选。']:
            with self.subTest(text=text):
                self.assertTrue(planner.validate(plan.model_copy(update={'reason':text}),state,reads))
        self.assertIsNone(planner.validate(plan.model_copy(update={'reason':'已勾选1/2组，可定位2个位号。'}),state,reads))

    def test_stock_difference_is_owned_by_progress_not_author_text(self):
        self.add_boards()
        self.raw['material46']['evidence']['groups61']=[dict(valid=True) for _ in range(26)]
        self.raw['progress98'].update(stockTotal=25,stock=4)
        state=self.state('下一步怎么核对物料？')
        plan=self.plan.model_copy(update=dict(area='bom',then='board',move='先对照物料表。'))
        plan=plan.model_copy(update=dict(then='assembly'))
        reads={'progress','bom','assembly'}
        self.assertEqual(state['现场进度']['未计入组数'],1)
        for text in ('已备4组，未勾21组，还有1组不可勾选。','还有21组未勾选，未计入1组。'):
            self.assertIsNone(planner.validate(plan.model_copy(update={'reason':text}),state,reads))
        for text in ('已备1组。','不能勾选时有4组未勾选。','另有21组不计入。','不可勾选25组。','需要1颗电阻。'):
            self.assertTrue(planner.validate(plan.model_copy(update={'reason':text}),state,reads),text)

    def test_missing_network_is_distinct_from_claiming_it(self):
        self.add_boards()
        state=self.state('甲板下一步怎么核对物料？')
        plan=self.plan.model_copy(update=dict(area='bom',then='board',move='先核对当前板。'))
        def check(reason):
            return planner.validate(plan.model_copy(update=dict(reason=reason)),state,{'progress','board','bom'})
        self.assertIsNone(check('已有板图，未查到原理图端点。'))
        self.assertIsNone(check('尚无可查原理图端点。'))
        self.assertTrue(check('甲板已读到原理图端点。'))
        self.assertTrue(check('对照器件本体的极性标记看有极性那一端。'))
        self.assertIsNone(check('请先核对该型号是否有极性。'))

    def test_pending_example_must_be_current_and_identifiable(self):
        self.add_boards()
        ev=self.raw['material46']['evidence']
        ev['links57'][0]['side']='顶面'
        g=ev['groups61'][0]
        g.update(model101='AC-4',qty=1,refs=['J4'])
        self.raw['progress98']['pending101']={'index':0,'ref':'J4'}
        state=self.state('采购还缺哪些？')
        self.assertEqual(state['现场进度']['未勾选示例']['型号'],'AC-4')
        self.assertEqual(state['定位目标'],dict(ref='J4',board='甲板'))
        self.assertNotIn('未勾选示例',self.state('乙板采购还缺哪些？')['现场进度'])
        for field,value in [('model101','BC-4'),('hold101',True),('qty',2)]:
            old=g.get(field)
            g[field]=value
            self.assertNotIn('未勾选示例',self.state('采购还缺哪些？')['现场进度'])
            g[field]=old
        self.raw['progress98']['stock']=2
        self.assertNotIn('未勾选示例',self.state()['现场进度'])

    def test_subject_is_not_an_instruction(self):
        self.add_boards()
        state=self.state('甲板下一步怎么核对物料？')
        plan=self.plan.model_copy(update=dict(area='bom',then='board'))
        def error(move):
            return planner.validate(plan.model_copy(update={'move':move}),state,{'progress','bom','board'})
        for move in ['对照原图补上电路依据。','不用先下单。','请核对该型号是否有极性。']:
            self.assertIsNone(error(move),move)
        for move in ['焊盘上的极性标识在哪里？','去看手册极性页。','补上电路图，再上电。','不用先下单，直接下单。','还缺很多，全部没买。']:
            self.assertTrue(error(move),move)

    def test_closed_loop_plans_require_read_only_steps(self):
        state=self.state()
        for action in ['请先接入电源再查看指示灯。','请插电后观察指示灯是否亮起。',
                       '请直接将程序下载到主板。','请打开电源。','接上外接电池。','开始烧录。']:
            plan=self.plan.model_copy(update={'move':action})
            self.assertTrue(planner.validate(plan,state,self.reads),action)
        for action in ['核对作者电源标记。','核对电源开关的封装。','查看作者演示里指示灯的状态。']:
            plan=self.plan.model_copy(update={'move':action})
            self.assertIsNone(planner.validate(plan,state,self.reads),action)

    def test_prefer_eda_path_in_fab_workspace(self):
        self.add_boards()
        self.req.step=2
        self.raw.update(done=2,workspace100=['fab'])
        state=self.state('下一步如何打样？')
        plan=self.plan.model_copy(update=dict(area='fab',then='bom',move='请先导出 Gerber。'))
        reads={'progress','fab','bom'}
        self.assertIn('快捷打样',planner.validate(plan,state,reads))
        self.assertIsNone(planner.validate(plan.model_copy(update={'move':'检查一键打样预览里的板框和钻孔。'}),state,reads))

    def test_select_specific_pair_before_comparing(self):
        self.add_boards()
        state=self.state('J4 跨板能共用吗？')
        self.assertIn('两个板名',state['对照缺口'])
        state=self.state('乙板和丙板 J4 能共用吗？')
        self.assertEqual([r['板名'] for r in state['位号资料']],['乙板'])
        self.assertIn('丙板',state['对照缺口'])
        self.assertNotIn('pin',state['工作区'])
        plan=self.plan.model_copy(update=dict(area='bom',then='board',move='按板分开核对。'))
        reply=planner.render(plan,state,['progress','compare','bom','board'],[],NS(requests=2,total_tokens=10))['reply']
        self.assertNotIn('甲板',reply['answer'])
        self.assertNotIn(plan.move,reply['action'])
        self.assertIn('丙板',reply['action'])
        state=self.state('甲板和乙板的 J4 一样吗？')
        self.assertNotIn('对照缺口',state)
        self.assertEqual(state['定位目标'],dict(board='甲板',ref='J4'))
        self.assertIn('分开',context98.guidance(state,'bom','')[1])

    def test_placeholder_models_cannot_promote_part_comparison(self):
        self.add_boards()
        for value in ('DNI','N/C','TestPoint','待核','UNKNOWN','DNP'):
            self.raw['progress98']['parts'][1]['model']=value
            self.assertFalse(self.state('甲板和乙板的 J4 能通用吗？')['位号资料'])

    def test_named_boards_are_not_part_designators(self):
        names=['CTRL2','IO3','输入板','副输入板']
        self.assertEqual(context98.reference('CTRL2 和 IO3 的 J4 一样吗？',[],names),'J4')
        self.assertEqual(context98.board_mentions('副输入板上的 R1',names)[0],['副输入板'])
        self.assertFalse(context98.reference('ESP32-S3 的固件一样吗？',[]))

    def test_schematic_is_bound_to_explicit_target(self):
        self.add_boards()
        self.raw['library84']={'schematic':['甲板 · U7 XX451 · 同名端点 2']}
        state=self.state('请查乙板原理图，下一步怎么核对？')
        self.assertEqual(state['目标板'],'乙板')
        self.assertEqual(state['目标板端点条数'],0)
        self.assertFalse(state['工作区'])
        self.assertEqual(state['必查'],[])
        reads={'progress','board','bom','schematic'}
        plan=self.plan.model_copy(update=dict(area='board',then='bom',move='请查看乙板对应原理图。'))
        self.assertIsNone(planner.validate(plan,state,reads))
        for changes in [dict(branch='甲板'),dict(evidence='schematic1'),dict(reason='已查到乙板的原理图端点。'),
                        dict(move='核对乙板 U7 对应的端点。'),dict(reason='乙板已勾选1组。')]:
            with self.subTest(changes=changes):
                self.assertTrue(planner.validate(plan.model_copy(update=changes),state,reads))
        self.raw['library84']['schematic'].append('乙板 · U2 AC33 · 同名端点 1')
        state=self.state()
        self.assertEqual(state['必查'],['schematic'])
        plan=plan.model_copy(update=dict(evidence='schematic2',branch='乙板'))
        self.assertTrue(planner.validate(plan,state,reads-{'schematic'}))
        self.assertIsNone(planner.validate(plan,state,reads))

    def test_author_lookup_recovers_from_missing_exact_term(self):
        index={'P3-1':'编译时选指定主控。','P3-2':'程序版本见下表。','P3-3':'元件清单见附件。'}
        self.assertEqual(list(planner.coaching99.search(index,'源码')),['P3-1','P3-2'])
        self.assertEqual(list(planner.coaching99.search(index,'编译')),['P3-1'])
        self.assertFalse(planner.coaching99.search(index,'无关词'))

    def test_public_only_counts_and_controlled_status(self):
        result=workspace.public_status({'状态':workspace.FOUND,'源码线索数':3,
                                        '文件':'unseen.cpp','内部路径':'hidden','重新读取原页':True})
        self.assertEqual(set(result),{'状态','源码线索数','重新读取原页'})
        for invalid in ({'状态':'private error'},None,{'状态':workspace.FOUND,'源码线索数':True},
                        {'状态':workspace.NO_ADDRESS,'源码线索数':3}):
            self.assertEqual(workspace.public_status(invalid),{'状态':workspace.READ_FAILED})
        page=NS(downloads84=[('archive.zip','https://image.lceda.cn/attachments/archive.zip')])
        with patch('src.agent_lab.resources.get',side_effect=ValueError('private error')):
            self.assertEqual(workspace.lookup(page,None)['状态'],workspace.NAME_ONLY)

    def test_explicit_adoption_reuses_live_snapshot_without_persisting_or_sending(self):
        from src.ui.project_space import capture
        project_url='https://oshwhub.com/example/wheel'
        attachment='https://image.lceda.cn/attachments/motor.cpp'
        page=NS(links=[attachment])
        lib=NS(blocks={'P1':'转速计项目。'})
        bridge=NS(state={'id':2,'url':project_url},_snapshot=('测速',lib))
        raw=dict(self.raw,q='没找到固件',step=5)
        original=capture(bridge)
        before=companion44.exchange(bridge,2,raw,'')['preview']
        with patch('src.agent_lab.reader.project',return_value=('测速',page)) as project, \
             patch('src.agent_lab.resources.get',return_value=b'void setup(){ Serial.begin(9600); }') as download:
            status=workspace.lookup(lib,project_url)
            self.assertEqual(status['状态'],workspace.FOUND)
            self.assertNotIn('motor.cpp',str(status))
            self.assertEqual(capture(bridge),original)
            self.assertEqual(companion44.exchange(bridge,2,raw,'')['preview'],before)
            index=workspace.recover_public101(lib,project_url)
            self.assertEqual(set(index),{'attachments','source'})
            self.assertIn('motor.cpp',str(index['attachments']))
            self.assertIn('Serial.begin',str(index['source']))
            index['source'].clear()
            self.assertTrue(workspace.recover_public101(lib,project_url)['source'])
            self.assertEqual(capture(bridge),original)
            project.assert_called_once_with(project_url)
            download.assert_called_once_with(attachment,8*1024*1024)

    def test_adoption_cache_bound_to_snapshot_url_and_attachment_candidates(self):
        url='https://oshwhub.com/example/controller'
        link='https://image.lceda.cn/attachments/motor.cpp'
        lib=NS(downloads84=[('motor.cpp',link)])
        with patch('src.agent_lab.resources.get',return_value=b'void setup(){}') as get:
            self.assertEqual(workspace.lookup(lib,url)['状态'],workspace.FOUND)
            workspace.recover_public101(lib,url)
            self.assertEqual(get.call_count,1)
            workspace.recover_public101(NS(downloads84=lib.downloads84),url)
            workspace.recover_public101(lib,url+'other')
            self.assertEqual(get.call_count,3)
            lib.downloads84=[('other.cpp',link.replace('motor','other'))]
            idx=workspace.recover_public101(lib,url+'other')
            self.assertIn('other.cpp',str(idx))
            self.assertNotIn('motor.cpp',str(idx))
            self.assertEqual(get.call_count,4)
            get.side_effect=OSError('unavailable')
            self.assertEqual(workspace.lookup(lib,url+'other')['状态'],workspace.NAME_ONLY)
            self.assertEqual(workspace.recover_public101(lib,url+'other')['source'],[])
            self.assertEqual(get.call_count,6)

    def test_slow_lookup_does_not_replace_newer_adoptable_index(self):
        lib=NS()
        url='https://oshwhub.com/example/controller'
        first=dict(attachments=['old.cpp'],source=['old.cpp L1 · setup'])
        second=dict(attachments=['new.cpp'],source=['new.cpp L1 · loop'])
        events=[]
        def fetch(pairs,page):
            events.append(page)
            if len(events)==1:
                workspace.lookup(lib,url)
                return first,True
            return second,True
        with patch.object(workspace,'_read_public',side_effect=fetch):
            workspace.lookup(lib,url)
            self.assertEqual(workspace.recover_public101(lib,url),second)
            self.assertEqual(events,[url,url])

    def test_recovery_keeps_public_limits_and_omits_nonpublic_links(self):
        refs=['https://other.invalid/x.cpp','https://image.lceda.cn/attachments/x.cpp?signature=private']
        refs.extend('https://image.lceda.cn/attachments/'+c+'.cpp' for c in 'xyz')
        lib=NS(downloads84=[('code.cpp',ref) for ref in refs])
        with patch('src.agent_lab.resources.get',return_value=b'// no recognized symbols') as get:
            result=workspace.recover_public101(lib,'https://oshwhub.com/demo/item')
            self.assertEqual([call.args[0] for call in get.call_args_list],refs[2:4])
            self.assertEqual(result['source'],[])
            self.assertNotIn('private',str(vars(lib).get('_public101','')))
        with patch('src.agent_lab.reader.project',side_effect=OSError('private')) as project:
            self.assertEqual(workspace.recover_public101(NS(), 'https://oshwhub.com/demo/item'),dict(attachments=[],source=[]))
            project.assert_called_once()

    def test_program_claims_must_match_lookup(self):
        state=self.state()
        found={'状态':workspace.FOUND,'源码线索数':4}
        for text in ['作者没有提供源码','固件已经适配','已经找到源码','请打开 main.cpp 核对','程序已编译成功']:
            with self.subTest(text=text):
                self.assertTrue(planner.validate(self.plan.model_copy(update={'reason':text}),state,self.reads))
        self.assertIsNone(planner.validate(self.plan,state,self.reads))
        for text in ['没有读到源码，不代表作者没有提供源码。','找到的是源码入口，不等于已取得源码。']:
            self.assertIsNone(planner.validate(self.plan.model_copy(update={'reason':text}),state,self.reads))
        for text in ['作者明确指出有成品固件。','我已帮你打开程序页面。','先焊接芯片。','可以烧录程序。']:
            self.assertTrue(planner.validate(self.plan.model_copy(update={'reason':text}),state,self.reads))
        self.assertTrue(planner.validate(self.plan.model_copy(update={'reason':'未找到任何源码'}),state,self.reads,public=found))
        self.assertIsNone(planner.validate(self.plan.model_copy(update={'reason':'查到了静态源码线索，还要核版。'}),state,self.reads,public=found))

    def test_one_round_of_feedback_lists_missing_tools(self):
        state=self.state()
        missing=planner.pending_queries(self.plan,state,set(),{}, {},True)
        for tool in ['inspect_stage(area="firmware")','inspect_stage(area="project")',
                     'inspect_progress','check_public','focus_workspace']:
            self.assertIn(tool,missing)

    @requires_agent
    def test_fallback_distinguishes_limits_and_errors(self):
        from pydantic_ai.exceptions import ModelHTTPError, UsageLimitExceeded
        for exc,reason in [(TimeoutError('private'),'超时'),(UsageLimitExceeded('private'),'上限'),
                           (ModelHTTPError(429,'private','private'),'限制请求')]:
            with patch.object(planner,'run',side_effect=exc):
                local=planner.execute(self.state())['local']
            self.assertIn(reason,local['recovery101']['reason'])
            self.assertNotIn('private',str(local))
            self.assertIn('本板',local['action'])
            self.assertNotIn('plan83',local)

    def offline(self, model, lookup):
        from pydantic_ai.models.function import FunctionModel
        @asynccontextmanager
        async def adapter():
            yield FunctionModel(model)
        with patch('src.providers.agent82.official_model',adapter):
            return planner.execute(self.state(),lookup)

    @requires_agent
    def test_actual_agent_corrects_missing_tools_and_stale_public_claim(self):
        from pydantic_ai.messages import ModelResponse, ToolCallPart as Call
        rounds=[]
        def model(messages,info):
            rounds.append(str(messages[-1]))
            if len(rounds)==2:
                self.assertIn('inspect_progress',rounds[-1])
                self.assertIn('check_public',rounds[-1])
                return ModelResponse(parts=[Call('inspect_stage',{'area':'project'}),
                    Call('inspect_progress',{}),Call('inspect_stage',{'area':'firmware'}),
                    Call('focus_workspace',{'target':'program'}),Call('check_public',{}),Call('check_public',{})])
            answer=self.plan.model_dump()
            if len(rounds)==3:
                self.assertNotIn('unseen.cpp',rounds[-1])
                answer['reason']='未找到任何源码。'
            if len(rounds)==4:
                self.assertIn('静态源码线索',rounds[-1])
                answer['reason']='查到了静态源码线索，还要核版。'
            return ModelResponse(parts=[Call(info.output_tools[0].name,answer)])
        lookup=Mock(return_value={'状态':workspace.FOUND,'源码线索数':2,'文件':'unseen.cpp'})
        result=self.offline(model,lookup)
        lookup.assert_called_once_with()
        meta=result['reply']['plan83']
        self.assertEqual(len(rounds),4)
        self.assertEqual(len(meta['errors']),2)
        self.assertEqual(meta['focus100']['target'],'program')
        self.assertEqual(meta['public100']['源码线索数'],2)
        self.assertIn('静态源码线索',str(meta['gaps']))
        self.assertNotIn('未识别到程序文件',str(meta['gaps']))

    @requires_agent
    def test_actual_agent_exhausts_retries_without_exposing_error_or_focus(self):
        from pydantic_ai.messages import ModelResponse, ToolCallPart as Call
        rounds=[]
        def model(messages,info):
            rounds.append(str(messages[-1]))
            if len(rounds)==1:
                return ModelResponse(parts=[Call('inspect_stage',{'area':'project'}),
                    Call('inspect_progress',{}),Call('inspect_stage',{'area':'firmware'}),
                    Call('focus_workspace',{'target':'program'}),Call('check_public',{})])
            answer=dict(self.plan.model_dump(),reason='作者没有提供源码。')
            return ModelResponse(parts=[Call(info.output_tools[0].name,answer)])
        lookup=Mock(side_effect=ValueError('private error'))
        result=self.offline(model,lookup)
        lookup.assert_called_once_with()
        self.assertLessEqual(len(rounds),8)
        self.assertNotIn('private',str(result)+str(rounds))
        self.assertNotIn('focus100',str(result))
        info=result['local']['recovery101']
        self.assertEqual(info['public100']['状态'],workspace.READ_FAILED)
        self.assertIn('源码',info['reason'])
        self.assertIn('附件区',result['local']['action'])
        self.assertNotIn('plan83',result['local'])
