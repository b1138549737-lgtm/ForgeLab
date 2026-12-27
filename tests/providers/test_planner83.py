import unittest
from types import SimpleNamespace

from src.providers.planner83 import Plan, preview, validate, render


class PlanTests(unittest.TestCase):
    def setUp(self):
        self.req = SimpleNamespace(matrix=False, trace=None, question='规划下一步', step=0,
                                   prompt='test\n{}', lines={'P1-1':'一款带有显示屏和按键的键盘。',
                                       'P1-2':'多功能键盘 - 开源硬件平台 (oshwhub.com)',
                                       'P1-3':'固件在附件中', 'P1-4':'1.0版本不再提供更新',
                                       'P1-5':'该板子未测试', 'E0-1':'不能当作作者依据'})
        self.raw = dict(plan83=True, vendor='deepseek', done=0)

    def state(self):
        return preview(self.req, self.raw)[1]

    def test_missing(self):
        table = self.state()['查询范围']
        self.assertNotIn('P1-2', table['test'])
        self.assertNotIn('P1-5', table['board'])
        self.assertIn('缺', table['board']['工程'])
        self.assertIn('未识别', table['firmware']['附件'])
        self.assertIn('P1-4', table['board'])

    def test_feedback(self):
        self.raw.update(done=3, followPlan83=True)
        self.req.step = 3
        self.req.question = '没找到固件'
        state = self.state()
        self.assertEqual(state['首步可选'], ['firmware'])
        plan = Plan(area='firmware', then='project', focus='collect', cite='P1-3')
        self.assertTrue(validate(plan, state, {'project'}))
        self.assertFalse(validate(plan, state, {'firmware','project'}))
        self.assertTrue(validate(plan.model_copy(update={'cite':'P1-1'}), state, {'firmware','project'}))
        data = render(plan, state, ['firmware','project'], [], SimpleNamespace(requests=2,total_tokens=300))
        self.assertEqual(data['reply']['plan83']['done'], 3)
        self.assertEqual(data['reply']['plan83']['step'], 5)
        self.assertIn('附件', data['reply']['action'])

    def test_no_approval_or_fabricated_source(self):
        self.req.question = '下一步验收'
        self.req.step = self.raw['done'] = 6
        plan = Plan(area='test', then='finish', focus='compare', cite='P1-1')
        self.assertFalse(validate(plan, self.state(), {'project','test'}))
        self.assertTrue(validate(plan.model_copy(update={'then':'fab'}), self.state(), {'project','test','fab'}))

    def test_exclusions(self):
        self.req.question = '下一步怎么测量电压'
        self.assertIsNone(preview(self.req,self.raw))
        self.req.question = '定位 FPC1'
        self.assertIsNone(preview(self.req,self.raw))
        self.req.question = '规划下一步'
        self.raw['vendor'] = 'other'
        self.assertIsNone(preview(self.req,self.raw))
