import unittest
from src.providers import best54 as b
class Ranking(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(b.pick([],[]),[])
    def test_deduplicate(self):
        self.assertEqual(b.pick([[t,1,100,0,[1]*84] for t in range(20)],[]),[0])
    def test_priority(self):
        rows=[[0,1,100,0,[0]*84],[12,.1,100,0,[50]*84]]
        self.assertEqual(b.pick(rows,[dict(start=12,text='按住开机')]),[12,0])
    def test_spacing(self):
        rows=[[i,.1,55,0,[i*6]*84] for i in range(40)]
        ts=b.pick(rows,[])
        self.assertLessEqual(len(ts),12)
        self.assertTrue(all(abs(a-c)>=5 for a in ts for c in ts if a!=c))
