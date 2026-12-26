from unittest import TestCase
from types import SimpleNamespace
from .evidence_levels import annotate


class LevelTests(TestCase):
    def setUp(self):
        self.nets={'K5':{'1':'q','4':'+5V','5':'+5V','2':'sw'},'P3':{'1':'GND','2':'sw'}}
        self.pads={str(i+1):[a/.254,b/.254] for i,(a,b) in enumerate([(2,0),(14.2,0),(14.2,12),(2,12),(0,6)])}
        self.lib=SimpleNamespace(purchase_nets={'B01':self.nets},schematic_nets={'B01':dict(self.nets)},
            board_rows={'B01':[['SRD-DC5V-SL-C','','','','','','K5']]},relay_pads={'B01':{'K5':self.pads}})

    def grades(self):
        rows=[dict(item=t,selection={'notes':[]}) for t in ('水泵','补光灯')]
        annotate(dict(materials=rows),self.lib,self.nets,'触点可驱动 12V 小型水泵 / LED 补光灯')
        return [x['selection']['level'] for x in rows]

    def test_load_name_does_not_inherit_voltage(self):
        self.assertEqual(self.grades(),['警告','待核'])

    def test_no_sheet(self):
        self.lib.schematic_nets={}
        self.assertEqual(self.grades(),['待核','待核'])

    def test_contact_moved(self):
        self.pads['5']=[99,10]
        self.assertEqual(self.grades(),['待核','待核'])

    def test_sheet_differs(self):
        self.lib.schematic_nets['B01']['P3']={'1':'GND','2':'other'}
        self.assertEqual(self.grades(),['待核','待核'])
