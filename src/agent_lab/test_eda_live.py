import unittest
from unittest.mock import patch
from src.eda.live import table,placement,lookup,trace,capture

class LiveTests(unittest.TestCase):
    def test_utf16_position(self):
        raw='Designator\tMid X\tMid Y\tLayer\nU3\t-2.4mm\t3mm\tT\n'
        p=placement(table(raw.encode('utf16')))
        self.assertEqual(p[0]['x'],-2.4)
        b=[['Designator','Value'],['U30','U3'],['U3','MCU']]
        self.assertEqual(lookup(b,p)[0]['bom'],'MCU')
        self.assertIn('无法唯一',lookup(b+b[2:],p)[0]['bom'])
    def test_changed(self):
        with patch('src.eda.live.identify',return_value={'board':'other'}),patch('src.eda.live.invoke') as invoke:
            with self.assertRaises(ValueError):capture('x',{'board':'target'})
            invoke.assert_not_called()
    def test_ambiguous_sheet(self):
        points=[dict(ref='U1')]
        with patch('src.eda.live.invoke',return_value=[['U1','a','P1'],['U1','b','P1']]):
            trace('x',{},points)
        self.assertEqual(points[0]['sheet'],'无法唯一定位')
