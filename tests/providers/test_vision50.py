import unittest
from src.providers import vision50 as v

class FrameEvidence(unittest.TestCase):
    def test_ids(self):
        tl={'length':100,'rows':[dict(start=i*5,end=i*5+4) for i in range(12)]}
        rows={i:'按钮' for i in range(1,13)}
        picks=[dict(segment=i,step=6,focus='按钮',at=777) for i in [True,0,13,1,1,*range(2,13)]]
        got=v.select(picks,tl,rows)
        self.assertEqual((len(got),got[0]['at']),(8,2))
    def test_privacy(self):
        self.assertFalse(v.safe('https://example.org'))
        self.assertFalse(v.safe('C:/private'))
    def test_not_assembly(self):
        with self.assertRaises(ValueError):
            v.select([dict(segment=1,step=5,focus='烧录')],{}, {1:'驱动程序'})
    def test_names(self):
        def row(s):
            return dict(obs=dict(text=s,software='',visible=''),action='Open.FEL',check='记录',title='界面',step=6)
        a,b,c=v.qualify([row('UsbTreeView'),row('usbTreeView'),row('flasher')])
        self.assertEqual(a['labels'],['UsbTreeView'])
        self.assertFalse(c['labels'])
        self.assertNotIn('Open.FEL',b['action'])
    def test_cancel_stale(self):
        from types import SimpleNamespace
        with self.assertRaises(ValueError):v.run(SimpleNamespace(state={'id':4}),5,'','read',{},None)
    def test_invalid_tag(self):
        with self.assertRaises(ValueError):v.load('a','../fake')
