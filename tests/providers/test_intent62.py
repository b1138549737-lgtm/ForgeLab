import json
import unittest
from src.providers import intent62 as a,choices60 as c,tutorial45 as t,fusion52 as f
from src.eda import bridge57 as b


class AuthorReview(unittest.TestCase):
    def test_author_list(self):
        quotes=['名称 数量 备注','连接器 2','每包10个','C12345','C23456','壳体 1','含面板与螺丝','附件','照片 2']
        lines={'P2-'+str(i):s for i,s in enumerate(quotes)}
        r=a.review(lines,'{}',dict(groups61=[dict(label='X C23456',group=5)]))
        self.assertEqual([p['qty'] for p in r['rows']],[2,1])
        self.assertEqual(r['rows'][0]['groups'],[5])
        self.assertEqual(r['rows'][0]['notes'],['每包10个'])
        self.assertEqual(r['notes'][0]['label'],'套件包含')

    def test_evidence(self):
        lines={'P1-1':'BOM 有误，检查原理图','P1-2':'先焊主板','P1-3':'PCB焊接效果展示',
               'E1-4':'先焊底板','P1-5':'可用优惠券买扩展板'}
        raw=json.dumps(dict(assembly=[dict(ref='P1-2',kind='order'),dict(ref='E1-4',kind='order')],
            choices=[dict(ref='P1-5',kind='optional',terms=['扩展板'],name='扩展板')],
            steps=[dict(step=5,ref='P1-3',action='检查 PCB 焊接',check='查看焊接位置')]))
        out=a.review(lines,raw,{})
        self.assertEqual(len(out['warnings']),1)
        self.assertEqual(len(out['notes']),1)
        self.assertTrue(out['notes'][0]['ai'])
        self.assertFalse(c.extract(lines,raw,{}))
        self.assertNotIn('ref',t.evaluate(lines,raw)[4])

    def test_large(self):
        refs=['D'+str(n) for n in range(1,301)]
        parts={r:dict(xy=[0,0],sch=dict(page='LED',model='LED sample'*5),matched={},layer=1) for r in refs}
        rows=[dict(ref=','.join(refs),qty=len(refs),name='LED')]
        ev=b.link(dict(parts=parts,pcb='Main'),rows)
        self.assertEqual(len(ev['links57']),300)
        self.assertIn('同组同面',ev['text'])
        self.assertIn('D300',ev['text'])
        self.assertEqual(ev['text'].count('装配核对板面'),1)

    def test_duplicate(self):
        doc=[('META',None,dict(board='x',title='x'))]
        for k,ref in enumerate(['SW3','SW3','R5']):
            doc.append(('COMPONENT',str(k),dict(x=2,y=3,layerId=1,attrs={'Designator':ref})))
        with self.assertRaises(ValueError):f.read_board({},doc)
        board=f.read_board({},doc,isolate=True)
        self.assertEqual(board['duplicates62'],{'SW3':2})
        self.assertEqual(list(board['parts']),['R5'])
        ev=b.link(board,[dict(ref='SW3',qty=1),dict(ref='R5',qty=1)])
        self.assertFalse(ev['groups61'][0]['valid'])
        self.assertTrue(ev['groups61'][1]['valid'])

    def test_discrepancy(self):
        groups=[dict(group=1,label='TFT 8pin',refs=['U5']),dict(group=2,label='TX1234 LED',qty=48,refs=['D1'])]
        hints=a.compare({'P1-1':'采用 OLED 屏','P1-2':'选用 WS2812 x 48 颗'},groups)
        self.assertEqual([v['refs'] for v in hints],[['U5'],['D1']])
        self.assertFalse(a.compare({'P1-3':'可扩展 OLED','P1-4':'WS2812 x 30 颗'},groups))
