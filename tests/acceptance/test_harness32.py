import unittest
from src.agent_lab.harness import classify, enrich, display_calls
from types import SimpleNamespace


class InterfaceTest(unittest.TestCase):
    def test_edges(self):
        pads=[[i,1+i%2,0,0,0,0,0,0,None] for i in range(36)]
        self.assertEqual(classify('X','36P',pads,36)[0],'hold')

    def test_through(self):
        pads=[[i,12,0,0,0,0,0,0,['ROUND',1]] for i in range(36)]
        self.assertEqual(classify('X','36P',pads,36)[0],'slot')
        self.assertEqual(classify('X','36P',pads,25)[0],'hold')

    def test_missing(self):
        self.assertEqual(classify('X','SMD',[],0)[0],'hold')
        self.assertEqual(display_calls({'test.zip':b'PKinvalid'}),[])

    def test_counts(self):
        lib=SimpleNamespace(board_rows={'A':[['','DW254R-11-25-85','','HDR-TH_25P-P2.54-V-F_1','','2','U8,U9']]})
        report=enrich(dict(links=[],materials=['需长排针'],source=[]),lib,{'A':2},None)
        item=report['connectors'][0]
        self.assertEqual(item['qty'],4)
        self.assertEqual(item['status'],'hold')
