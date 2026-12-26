from unittest import TestCase
from types import SimpleNamespace
from .guide import Hint,verify
from .selection import complete_loads


class WorkflowTests(TestCase):
    def test_missing_and_duplicate_evidence(self):
        h=Hint(step=2,ref='E1',quote='PCB1',action='核对 PCB1 的板名')
        self.assertFalse(verify([h],{}))
        self.assertFalse(verify([h,h],{'E1':'PCB1'}))
        self.assertEqual(verify([h],{'E1':'PCB1'})['2']['quote'],'PCB1')

    def test_separate_pump_from_supply(self):
        kit={'materials':[{'text':'水泵电源'}]}
        lib=SimpleNamespace(blocks={'P1':'继电器控制水泵和补光灯，土壤湿度传感器'})
        complete_loads(kit,lib)
        complete_loads(kit,lib)
        self.assertEqual(len(kit['materials']),4)
        self.assertEqual(kit['materials'][1]['item'],'浇水泵')

    def test_does_not_infer_load_from_driver(self):
        kit={'materials':[]}
        complete_loads(kit,SimpleNamespace(blocks={'P1':'电机驱动与继电器'}))
        self.assertFalse(kit['materials'])
