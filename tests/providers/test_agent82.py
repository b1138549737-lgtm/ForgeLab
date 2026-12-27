import json
import unittest
from src.providers.agent82 import Decision, shared, validate
from src.providers.tutorial45 import focus80, repair82


class AgentTests(unittest.TestCase):
    def setUp(self):
        self.target = dict(board='main', ref='FPC1', side='顶面')
        self.ev = dict(board66='main', fingerprint57='a',
                       groups61=[dict(group=3, label='AFC24-S10FIA-00', qty=1,
                                      valid=True, refs=['FPC1'])],
                       links57=[dict(ref='FPC1', side='顶面')],
                       view59={'pads': {'FPC1': [['1', 1, 0, 0]]}})
        self.extra = dict(memory82=dict(self.target, fp='a'), evidence=self.ev)
        self.card = shared(self.extra)

    def test_memory(self):
        self.assertEqual(self.card['ref'], 'FPC1')
        self.assertEqual(focus80(self.extra)['group'], 3)
        self.assertIsNone(shared(dict(self.extra, q='FPC2 在哪里')))
        self.assertIsNone(shared(dict(self.extra, q='FPC1 和 FPC2')))
        self.assertIsNone(shared(dict(self.extra, q='新的问题')))
        self.assertEqual(shared(dict(self.extra, q='它的方向'))['side'], '顶面')
        self.ev['fingerprint57'] = 'other'
        self.assertIsNone(shared(self.extra))
        self.assertIsNone(focus80(self.extra))

    def test_require_fresh_tool_reads(self):
        d = Decision(**self.target, model='AFC24-S10FIA-00', action='locate')
        self.assertTrue(validate(self.card, d, set()))
        self.assertTrue(validate(self.card, d, {'bom'}))
        reads = {'bom', 'pads'}
        self.assertFalse(validate(self.card, d, reads))
        for field in ('board', 'model', 'side', 'ref'):
            self.assertTrue(validate(self.card, d.model_copy(update={field: 'wrong'}), reads))

    def test_targeted_repair(self):
        steps = [{} for _ in range(7)]
        accepted = steps[3] = dict(ref='E0-1', action='已通过')
        def complete(query, limit):
            self.assertNotIn('第4步', query)
            rows = [dict(step=5, ref='E0-1', action='在顶面定位FPC1',
                         check='对照封装图核对1号焊盘'), dict(step=4, ref='E0-1')]
            return dict(choices=[dict(message=dict(content=json.dumps(dict(steps=rows))))],
                        usage=dict(total_tokens=12))
        self.assertEqual(repair82(steps, ['未说明板面']*7, self.card, complete), 12)
        self.assertIs(steps[3], accepted)
        self.assertEqual(steps[4]['corrected82'], '未说明板面')
        self.assertEqual(repair82(steps, ['']*7, self.card, self.fail), 0)

    def test_keep_on_failure(self):
        steps = [{} for _ in range(7)]
        audit = ['缺资料'] * 7
        repair82(steps, audit, self.card, lambda *_: {})
        self.assertFalse(any(steps))
        self.assertIn('未完成', audit[4])
