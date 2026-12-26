from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace
from .knowledge import scan
from .priorities import category,basics
from .manual_lookup import _check


class PriorityTests(TestCase):
    def test_classify(self):
        for name,rank in [('ESP32C3FH4',0),('DHT11',0),('TYPE-C',1),('AO3401',1),('HDR-M_2.54_1x4P',2)]:
            self.assertEqual(category(name,['U1'])[0],rank)

    @patch('src.agent_lab.knowledge.lookup',return_value={'status':'demo'})
    def test_order_and_local(self,lookup):
        parts={'H1':'HDR-M','U1':'DHT11','Q1':'AO3401'}
        docs=scan(dict(parts=parts),dict.fromkeys(parts.values(),''))
        self.assertEqual([x['priority'] for x in docs],[0,1,2])
        self.assertEqual(lookup.call_args_list[-1].args,(('HDR-M',''),True,False))

    def test_passive(self):
        lib=SimpleNamespace(board_rows={'B01':[['100nF','','','C0603','','','C1,C2']]})
        self.assertEqual(basics(lib,'B01'),[['C1,C2','100nF','C0603']])

    def test_missing_network(self):
        report=dict(parts={'U1':'AHT20'},connectors=[],paths=[])
        item=dict(ref='U1',page=0,text='通常用于采集温湿度',stage='采集',code_index=4)
        a=_check(report,{},[item])[0]
        self.assertEqual((a['stage'],a['code_index']),('待核',-1))
        self.assertEqual(_check(report,{},[dict(item,text='数据送入主控')]),[])
