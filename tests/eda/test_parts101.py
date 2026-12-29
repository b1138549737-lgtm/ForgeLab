"""BOM state and identity stay separate from a board's geometry."""
import unittest
from src.eda.coach66 import snapshot66
from src.eda.parts101 import identity, mount_note


class Parts101(unittest.TestCase):
    @staticmethod
    def example(**row):
        return snapshot66(dict(name='demo', border='M0 0L10 0L10 10Z', layers={},
            points=[dict(ref='R1', side='B', x=0, y=0,
                         pads=[['1', 2, 0, 0, 'RECT', 1, 1, 0]])],
            lines=[dict({'refs':['R1'], 'model':'EXAMPLE-10K','pkg':'R0603','qty':1}, **row)]))

    def test_allow_exact_model_and_show_its_mount_side(self):
        ev = self.example()
        self.assertEqual(ev['links57'][0]['side'],'底面')
        g = ev['groups61'][0]
        self.assertTrue(g['valid'])
        self.assertEqual(g['model101'],'EXAMPLE-10K')
        self.assertFalse(g['reason101'])
        self.assertFalse(ev['issues'])

    def test_no_order_for_unknown_model_or_optional_designator(self):
        for row in ({'DNP':'yes'}, {'是否贴装':'否'}, {'备注':'按需安装'},
                    {'status':'Do not populate'}, {'说明':'DNI'}):
            with self.subTest(row=row):
                ev=self.example(**row)
                self.assertTrue(ev['groups61'][0]['hold101'])
                self.assertFalse(ev['groups61'][0]['valid'])
        self.assertFalse(mount_note({'DNP':'0','说明':'建议检查'}))
        self.assertFalse(identity('NCV1234')['hold101'])
        self.assertTrue(self.example(model='')['groups61'][0]['reason101'])
        self.assertIn('测试焊盘',identity('',label='testPoint pad')['reason101'])

    def test_nc_contact_is_distinct_from_a_vacant_position(self):
        self.assertFalse(identity('SW-NC-01', label='SPDT NO/NC')['hold101'])
        self.assertFalse(mount_note({'备注':'NO/NC 触点'}))
        for token in ('NC', 'N/C', 'nc'):
            self.assertTrue(identity(token)['hold101'])
            self.assertEqual(identity(token)['model101'], '')
            self.assertTrue(mount_note({'备注':token}))
        self.assertTrue(identity('SW-NC-01', note='DNP')['hold101'])

    def test_quantities_and_content_change_are_checked(self):
        a=self.example()
        self.assertEqual(self.example()['fingerprint57'],a['fingerprint57'])
        for row in ({'qty':2}, {'model':'NEW-MODEL'}, {'装配':'否'}):
            self.assertNotEqual(self.example(**row)['fingerprint57'],a['fingerprint57'])
        self.assertFalse(self.example(qty=2)['groups61'][0]['valid'])
        for n in (0,True,'1',-3):
            with self.assertRaises(ValueError):
                self.example(qty=n)
