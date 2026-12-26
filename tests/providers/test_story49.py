import unittest,json
from src.providers.story49 import parse,grounded,review_card

class Chapters(unittest.TestCase):
    def read(self,i):
        d=dict(step=5,segment=i,title='装配',action='观察接口',check='数引脚',ref='fake',start=230)
        return parse(json.dumps([d,d]),{}, {1:'FPC'},dict(rows=[dict(start=1,end=2)]))
    def test_original_time(self):
        rows=self.read(1)
        self.assertEqual(len(rows),1)
        self.assertEqual((rows[0]['start'],rows[0]['ref']),(1,''))
    def test_invalid(self):
        for i in (0,True,3,'1'):
            with self.assertRaises(ValueError):self.read(i)
    def test_driver_is_not_assembly(self):
        self.assertFalse(grounded(self.read(1)[0],{1:'刷机程序',2:'UAC',3:'FPC'}))
        self.assertTrue(grounded(self.read(1)[0],{1:'FPC引脚'}))
    def test_no_unverified_button_sequence(self):
        for step in (6,7):
            c=review_card(dict(step=step,action='按住第五个按键',check='成功'))
            self.assertNotIn('第五',c['action'])
            self.assertIn('同版',c['check'])
