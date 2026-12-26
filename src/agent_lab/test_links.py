import unittest
from src.ui.step_links import classify,match_rows,assemble

class Links(unittest.TestCase):
    boms=[dict(bom=[['屏','ABC123','—','—','C12345',2,'U1, U2','待核']])]
    def test_exact(self):
        self.assertEqual(match_rows(self.boms,'确认 U2'),[[0,0]])
        self.assertEqual(match_rows(self.boms,'U20 ABC123X'),[])
        self.assertEqual(match_rows(self.boms*2,'屏 ABC123'),[[0,0],[1,0]])
    def test_held(self):
        for task in ('直接上电','执行脚本','以 V2 为准','核对型号 ABC345'):
            item=dict(task=task,ref='P1',area='装配',quote='先核对 ABC123 再上电')
            self.assertTrue(assemble([[],[],[],[],[]],{'evidence':[item]})[2][0]['hold'])
    def test_separate(self):
        item=dict(task='核对屏幕型号 ABC123',ref='P1',area='装配',quote='先核对 ABC123 再上电')
        self.assertEqual(classify(item),'隐藏引文')
        card=assemble([self.boms,[],[],[],[]],{'evidence':[item]})[2][0]
        self.assertNotIn('上电',card['text'])
        self.assertEqual(card['links'],[[0,0]])

    def test_facts_only(self):
        item=dict(task='准备 ABC123 和无证据的 XYZ789',ref='A2',area='装配',quote='ABC123 · U2')
        cards=assemble([self.boms,[],[],[],[]],{'evidence':[item]})[2]
        self.assertNotIn('XYZ789',str(cards))
        self.assertTrue(cards[0]['recovered'])
        self.assertEqual(cards[0]['links'],[[0,0]])
    def test_filename_only(self):
        item=dict(task='执行脚本',ref='P2',area='烧录',quote='display.hex')
        cards=assemble([[],[],[],[],[]],{'evidence':[item]})[3]
        self.assertNotIn('执行脚本',str(cards))
        self.assertIn('display.hex',cards[0]['name'])
    def test_chinese_name(self):
        self.assertEqual(match_rows([dict(bom=[['—','—','陶瓷灯丝','—','—',4,'—','—']])],'陶瓷灯丝选用38mm'),[[0,0]])
