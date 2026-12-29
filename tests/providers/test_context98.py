import json
import unittest
from types import SimpleNamespace as NS

from src.providers import context98 as ctx, planner83 as planner


class ContextTests(unittest.TestCase):
    def setUp(self):
        self.boards = [{'板名': b} for b in ('main', 'screen')]
        self.parts = [dict(board=b, model=m, ref='J1', side=s) for b, m, s in
                      [('main', 'A-12', '顶面'), ('screen', 'B-12', '底面')]]
        self.raw = dict(plan83=True, tree84=True, vendor='deepseek', done=3,
                        branches84=[dict(board=b['板名']) for b in self.boards],
                        progress98=dict(stock=0, joints=0, failed=0, parts=self.parts))
        self.req = NS(matrix=False, trace=None, step=3, question='两边通用吗？',
                      lines={}, prompt='rules\n'+json.dumps({'历史对话（不作工程证明）':[{'用户':'请看 J1'}]}))

    def test_scoped_follow_up(self):
        self.assertEqual(ctx.reference('两边通用吗', [{'用户':'J1'}]), 'J1')
        self.assertFalse(ctx.reference('通用吗', [{'用户':'J1 和 J2'}]))
        self.assertFalse(ctx.reference('通用吗', [{'用户':'J1'}, {'用户':'新话题'}]))
        self.assertFalse(ctx.reference('下一步', [{'用户':'J1'}]))
        self.req.question = 'J1 短路，下一步怎么做'
        self.assertIsNone(planner.preview(self.req, self.raw))

    def test_tool_requirements(self):
        state = planner.preview(self.req, self.raw)[1]
        plan = planner.BranchPlan(area='bom', then='board', branch='', cite='',
                                  evidence='attachments1', focus='compare')
        reads = {'board','bom','attachments'}
        for key in ['progress', 'compare']:
            self.assertIn(key, planner.validate(plan, state, reads))
            reads.add(key)
        self.assertFalse(planner.validate(plan, state, reads))
        result = planner.render(plan, state, list(reads), [], NS(requests=2, total_tokens=100))
        self.assertIn('分开', result['reply']['action'])
        self.assertIn('B-12', result['reply']['answer'])
        self.assertEqual(result['reply']['plan83']['ref98'], 'J1')

    def test_missing_or_inconsistent(self):
        self.parts.pop()
        rows = ctx.matches(self.raw, self.boards, 'J1')
        state = {'现场进度':{'当前板':'main'}, '核对位号':'J1','位号资料':rows}
        self.assertIn('还不能', ctx.guidance(state,'bom','')[1])
        for change in ({}, {'board':'unrelated'}, {'model':'UNKNOWN'}, {'side':'未知'}):
            self.parts.append(dict(self.parts[0], **change))
            self.assertFalse(ctx.matches(self.raw, self.boards, 'J1'))
            self.parts.pop()

    def test_counts(self):
        self.raw['progress98'].update(stock=True, joints=-1, failed=99)
        card = ctx.clean_card(self.raw, True)
        for key in ('备料勾选组数','已标记焊接位号数','验收异常数'):
            self.assertIsNone(card[key])

    def test_version_citation(self):
        self.req.question = '从哪开始'
        self.req.step = self.raw['done'] = 0
        self.req.lines = {'P1-1':'带有显示屏的键盘','P1-2':'旧版不再更新'}
        state = planner.preview(self.req, dict(self.raw, tree84=False))[1]
        plan = planner.Plan(area='project', then='board', cite='', focus='clarify')
        r = planner.render(plan, state, ['project','board'], [], NS(requests=1,total_tokens=0))
        self.assertIn('旧版', r['reply']['citation'])

    def test_real_tool_loop_retries_missing_comparison(self):
        from contextlib import asynccontextmanager
        from unittest.mock import patch
        try:
            from pydantic_ai.models.function import FunctionModel
            from pydantic_ai.messages import ModelResponse, ToolCallPart
        except ImportError:
            self.skipTest("optional agent dependencies")
        state = planner.preview(self.req, self.raw)[1]
        rounds = []
        state['工作区'] = {'pin':'定位 J1'}
        state['定位目标'] = {'board':'main','ref':'J1'}

        def model(messages, info):
            rounds.append(len(messages))
            if len(rounds) == 1:
                return ModelResponse(parts=[
                    ToolCallPart('inspect_stage', {'area':'board'}),
                    ToolCallPart('inspect_stage', {'area':'bom'}),
                    ToolCallPart('inspect_progress', {}),
                    ToolCallPart('focus_workspace', {'target':'pin'}),
                    ToolCallPart('read_material', {'kind':'attachments'})])
            if len(rounds) == 3:
                self.assertIn('compare_reference', str(messages[-1]))
                return ModelResponse(parts=[ToolCallPart('compare_reference', {})])
            answer = dict(area='bom', then='board', branch='', cite='',
                          evidence='attachments1', focus='compare', reason='需要核对型号',
                          move='分开核对两份物料表', observe='型号是否相同？', author_id='')
            return ModelResponse(parts=[ToolCallPart(info.output_tools[0].name, answer)])

        @asynccontextmanager
        async def offline():
            yield FunctionModel(model)

        with patch('src.providers.agent82.official_model', offline):
            reply = planner.execute(state)['reply']
        self.assertIn('分开', reply['action'])
        self.assertEqual(len(reply['plan83']['errors']), 1)
        self.assertEqual(len(rounds), 4)
        self.assertEqual(reply['plan83']['focus100']['ref'], 'J1')
