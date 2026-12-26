import unittest
from src.providers import photo53 as p
class PhotoAlignment(unittest.TestCase):
    def test_multiple(self):
        self.assertIn('error',p.align('',{'passBoard':True},{'type':'multiple'}))
    def test_invalid_anchor(self):
        for x in [None,-1,float('inf'),True,1001]:
            self.assertIn('error',p.align('',{'passBoard':True},dict(type='single',screws=[[x,5]]*4)))
    def test_wrong_board(self):
        with self.assertRaises(ValueError):p.check_board({'passBoard':False})
    def test_no_lateral_evidence(self):
        self.assertFalse(p.summarize({'anchors':[]},{'keys':[]})['sideHint'])
    def test_key_row(self):
        side=dict(SW6=[.3,.5],SW2=[.3,.4])
        for points,expected in [([[300,500],[300,400]],True),([[300,500]]*3,False),([[900,500],[900,400]],False)]:
            self.assertEqual(p.summarize(dict(side=side),dict(keys=points))['sideHint'],expected)
    def test_seek_limit(self):
        with self.assertRaises(ValueError):p.follow({'length':50},10,19,[],{})
    def test_manual_does_not_imply_visible(self):
        self.assertFalse(p.summarize({'anchors':[]},{'keys':[[1,2],[3,4]]},True)['sideHint'])
    def test_missing_screws(self):
        with self.assertRaises(ValueError):p.check_board(dict(passBoard=True,parts={}))
