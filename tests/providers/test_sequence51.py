import unittest
from src.providers import sequence51 as seq

class Comparison(unittest.TestCase):
    def test_bounds(self):
        for x in [True,float('nan'),-1,50]:
            with self.assertRaises(ValueError):seq.window(30,x,10)
        for end in (0,0.5,37,100):
            with self.assertRaises(ValueError):seq.window(100,0,end)
        self.assertEqual(seq.window(30,4,10),[4,6,8,10])
    def test_suggest(self):
        tl=dict(length=90,rows=[dict(start=5,text='把它连上'),dict(start=88,text='启动')])
        item=dict(cards=[dict(start=6,end=7,step=6),dict(start=87,end=88,step=7)])
        self.assertEqual(seq.suggest(tl,item,6),[dict(label='连接与识别',start=3,end=10,index=0)])
        self.assertLess(seq.suggest(tl,item,7)[0]['end'],90)
        self.assertEqual(seq.suggest(tl,item,3),[])
    def test_empty(self):
        with self.assertRaises(ValueError):seq.sample({'cards':[]},{},0,0,5)
    def test_progress(self):
        c=seq.qualify(dict(change='校验完成',frames=['100%','59%','切换','亮'],title='成功',author='已完成'))
        self.assertIn('不能',c['author'])
    def test_name(self):
        c=seq.qualify(dict(change='新增项',frames=['设备树'],title='USB-GPU',author='成功'))
        self.assertNotIn('GPU',c['title'])
    def test_expired(self):
        from types import SimpleNamespace
        with self.assertRaises(ValueError):seq.run(SimpleNamespace(state={'id':2}),1,'','read',{},None)
    def test_frames(self):
        def fake(parts,n):return {'choices':[{'message':{'content':'{"frames":["x"]}'}}]}
        with self.assertRaises(ValueError):seq.compare(dict(times=[],images=[]),fake)
