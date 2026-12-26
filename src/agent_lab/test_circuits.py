import unittest
from types import SimpleNamespace
from .circuits import circuits


class CircuitTests(unittest.TestCase):
    def setUp(self):
        nets = {'U1': {'1':'SDA','2':'SCL','3':'GND'}, 'U2': {'4':'SDA','5':'SCL','6':'GND'}}
        self.lib = SimpleNamespace(board_rows={'B1':[['x','chip','','','','','U1']]},
                                   schematic_nets={'B1':nets},purchase_nets={'B1':nets})

    def test_common(self):
        item = circuits(self.lib,'B1')[0]
        self.assertEqual(len(item['lines']),2)
        self.assertIn('I²C',item['role'])

    def test_missing_peer(self):
        self.lib.purchase_nets={'B1':{'U1':{'1':'SDA'}}}
        self.assertFalse(circuits(self.lib,'B1')[0]['lines'])

    def test_different_board(self):
        self.assertEqual(circuits(self.lib,'B2'),[])
        self.assertEqual(circuits(None,''),[])

    def test_conflict(self):
        self.lib.purchase_nets={'B1':{'U1':{'1':'OTHER'}}}
        self.assertEqual(circuits(self.lib,'B1')[0]['conflicts'],['1'])
