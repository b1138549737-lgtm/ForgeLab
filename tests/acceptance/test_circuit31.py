from types import SimpleNamespace
import unittest
from src.agent_lab.circuit_review import edges, check


class Joint(unittest.TestCase):
    def setUp(self):
        pins={'1':'GND','2':'SCL','3':'SDA','4':'3.3V'}
        self.lib=SimpleNamespace(board_index=[dict(tag=t,name=t) for t in ['A','B']],
            board_rows={t:[['Header','Pin','','','','1','H1']] for t in ['A','B']},
            purchase_nets={t:{'H1':dict(pins)} for t in ['A','B']},
            schematic_nets={t:{'H1':dict(pins)} for t in ['A','B']},blocks={})

    def test_two_sides(self):
        self.assertEqual(edges(self.lib)[0]['both'],2)
        self.lib.schematic_nets['A']={}
        self.assertEqual(edges(self.lib)[0]['both'],0)

    def test_reversed(self):
        self.lib.purchase_nets['B']['H1'].update({'2':'SDA','3':'SCL'})
        self.assertFalse(edges(self.lib))

    def test_conflict(self):
        self.lib.schematic_nets['A']['H1']['2']='RESET'
        self.assertEqual(edges(self.lib)[0]['mismatch'],1)

    def test_only_power(self):
        for n in self.lib.purchase_nets.values():
            n['H1'].update({'2':'VCC','3':'GND'})
        self.assertFalse(edges(self.lib))

    def test_unknown_board(self):
        with self.assertRaises(ValueError):check(self.lib,{},['C'],[])

    def test_missing_dependency(self):
        graph={'items':[dict(tag='A',needs=['B'])]}
        self.assertIn('配套待补核',check(self.lib,graph,['A'],[])['alerts'][0])
        self.assertNotIn('配套待补核',str(check(self.lib,graph,['A','B'],[])['alerts']))

    def test_source(self):
        self.lib.board_rows['A'][0][1]='STM32F103CBT6'
        x=check(self.lib,{},['A'],[('project','<Device>STM32F103RB</Device>')])
        self.assertIn('暂停写入',str(x['alerts']))
