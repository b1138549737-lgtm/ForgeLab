from unittest import TestCase
from types import SimpleNamespace
from .functions_map import packet,validate


class FunctionalGroups(TestCase):
    def setUp(self):
        rows=[['','HEADER','','HDR-TH','','','U2'],['','10M','','R0402','','','U4'],['','ESP32C3','','QFN','','','U3']]
        self.lib=SimpleNamespace(board_rows={'B01':rows},blocks={})
        self.data=packet(self.lib,'B01')

    def test_wrong_board(self):
        self.assertEqual(packet(self.lib,'B02'),{})

    def test_package_override(self):
        result=validate(self.data,{'主控':['U2','U3','U99'],'时钟':['U4']})
        self.assertEqual({r['name']:r['refs'] for r in result},{'接口':['U2'],'主控':['U3']})

    def test_ambiguous(self):
        result=validate(self.data,{'显示':['U3'],'主控':['U3'],'unknown':['U4']})
        self.assertEqual([g['name'] for g in result],['接口'])

    def test_attachment(self):
        lib=SimpleNamespace(blocks={'A1':'型号 位号\n— · abc · abc · QFN · C1 · 1 · U1'})
        self.assertEqual(packet(lib,'')['source'],'附件')
        self.assertEqual(packet(lib,'')['edges'],[])

    def test_bad_ref(self):
        self.assertFalse(validate({'parts':{'U1':'foo'}},{'主控':['U1','INVALID']}))
