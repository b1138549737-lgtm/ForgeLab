import json
import unittest
from src.providers.tutorial45 import check81, evaluate, evidence81


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.ev = dict(board66='pcb_main',
                       groups61=[dict(group=8, label='AFC24-S10FIA-00 C262680',
                                      qty=1, valid=True, refs=['FPC1'])],
                       links57=[dict(ref='FPC1', issue='快照不含原理图核对', side='顶面')],
                       view59={'pads': {'FPC1': [['1', 1, 0, 0], ['2', 1, 3, 0]]}})
        self.extra = dict(note='请查 FPC1', evidence=self.ev)
        self.card = evidence81(self.extra)

    def test_citation(self):
        row = dict(step=5, ref='E0-1', action='读E0-1，在顶面定位FPC1的1号焊盘',
                   check='对照封装图核对2个焊盘')
        raw = json.dumps(dict(steps=[row]), ensure_ascii=False)
        accepted = evaluate({'E0-1': self.card['quote']}, raw, self.card)
        self.assertEqual(accepted[4].get('ref'), 'E0-1')
        self.assertFalse(evaluate({'E0-1': '其他板'}, raw, self.card)[4].get('ref'))

    def test_wrong_target(self):
        for text in ('底面FPC1', '顶面FPC2', '顶面FPC1 朝上', '顶面FPC1 2号焊盘',
                     'pcb_disp 顶面FPC1', '顶面FPC1 第9组', '顶面FPC1 已确认'):
            self.assertTrue(check81(self.card, 4, text), text)
        self.assertFalse(check81(self.card, 3, '查FPC1 AFC24-S10FIA-00'))
        self.assertTrue(check81(self.card, 3, '查FPC1 AFC24-S10FIA-001 C262680'))

    def test_no_guesses(self):
        self.ev['view59']['pads']['FPC1'][1][0] = '1'
        self.assertFalse(evidence81(self.extra)['pin'])
        self.ev['view59']['pads']['FPC1'][1][1] = 2
        self.assertIsNone(evidence81(self.extra))

    def test_conflicts(self):
        for key in ('issues', 'design60'):
            self.assertIsNone(evidence81(dict(self.extra, evidence={**self.ev, key: ['冲突']})))
        self.assertIsNone(evidence81(dict(self.extra, note='FPC1 FPC2')))
        self.ev['groups61'][0]['qty'] = 3
        self.assertIsNone(evidence81(self.extra))
