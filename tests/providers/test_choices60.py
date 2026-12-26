import json
import unittest
from src.providers import choices60 as f


class ChoicesTest(unittest.TestCase):
    def setUp(self):
        self.parts={}
        self.ev={'links57':[]}
        for r,net,model in [('R1','a','10kΩ R0402'),('R2','a','MF52A test'),('R3','b','10kΩ R0402')]:
            self.parts[r]=dict(pins={'1':'GND','2':net},matched={'1':'GND'})
            self.ev['links57'].append(dict(ref=r,issue='',linked=True,label=model,matched=1))
        f.enrich({'parts':self.parts},self.ev)

    def one(self,q):
        return f.extract({'P2-7':q},'{}',self.ev)[0]

    def test_short(self):
        self.assertEqual(f.expanded('R11,12电阻二选一'),['R11','R12'])
        self.assertEqual(f.expanded('R11、12、13 二选一'),['R11','R12','R13'])
        self.assertFalse(f.expanded('10K,20K'))
        self.assertTrue(self.one('R1,2二选一')['countable'])

    def test_parallel(self):
        choice=self.one('NTC和10K贴片电阻二选一')
        self.assertEqual(choice['refs'],['R2','R1'])
        self.assertTrue(choice['countable'])
        self.ev['links57'][1]['parallel60'].append('R3')
        self.assertFalse(self.one('NTC和10K贴片电阻二选一')['countable'])

    def test_no_guess(self):
        self.assertFalse(self.one('正向反向电阻二选一')['countable'])
        self.assertFalse(self.one('R1,3二选一')['countable'])
        self.ev['links57'][1]['issue']='不装'
        self.assertFalse(self.one('R1,2二选一')['countable'])

    def test_missing_quote(self):
        response=json.dumps({'choices':[dict(ref='P1-2',kind='optional',name='错误物料',terms=['R1'])]})
        for key in ('P1-2','E1-2','U1-2'):
            self.assertFalse(f.extract({key:'电阻可选'},response,self.ev))
        self.assertFalse(f.extract({'E1-2':'R1,2二选一'},'{}',self.ev))

    def test_conflicts(self):
        lines={'P3-1':'R1,2二选一','P3-2':'R2,3二选一'}
        self.assertFalse(any(c['countable'] for c in f.extract(lines,'{}',self.ev)))
        for q in ('R1和R2不是二选一','R1-R2二选一','NTC与跳线二选一'):
            self.assertIsNone(f.pair_choice(q,'P1-1',{}))
        self.assertFalse(self.one('如果使用扩展板，R1,2二选一')['countable'])

    def test_idle_board_ticket(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        from src.eda import bridge57 as b, design60 as d
        br=SimpleNamespace(state={'id':1})
        with patch.object(b,'sessions',return_value=[dict(id='1',title='A')]),patch.object(
            b,'identify',side_effect=ValueError('请双击目标 PCB，看到铜线后重新检测。')),patch.object(
            d,'project_info',return_value=dict(title='A',boards=['A','B'])),patch.object(d,'read') as read:
            k=b.request(br,1,'list','')['items'][0]['key']
            choice=b.request(br,1,'identify',k)
            self.assertEqual(choice['boards'],['A','B'])
            for name in ('C','A'):
                self.assertIn('error',b.request(br,1,'design',choice['key'],name))
            read.assert_not_called()
