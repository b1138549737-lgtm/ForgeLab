import unittest
from types import SimpleNamespace
from unittest.mock import patch
from src.eda import bridge57 as b
from src.providers import tutorial45 as t

class LinkTests(unittest.TestCase):
    def setUp(self):
        self.part=dict(xy=[2,3],layer=2,sch=dict(page='控制',model='测试'),matched={'1':'GND'})
        self.board=dict(pcb='PCB1',parts={'U1':self.part})
        self.row=dict(ref='U1',qty=1,package='DIP8')
        self.br=SimpleNamespace(state=dict(id=1,url='https://oshwhub.com/example/project'),
            _snapshot=('示例',SimpleNamespace(blocks={'P1':'项目功能展示'})))

    def test_join(self):
        ev=b.link(self.board,[self.row])
        self.assertFalse(ev['issues'])
        self.assertIn('底面',ev['text'])
        self.assertEqual(ev['links57'][0]['matched'],1)
        self.assertNotIn('[2, 3]',ev['text'])

    def test_conflict(self):
        for changes in [dict(sch=None),dict(layer=7),dict(conflicts=['1'])]:
            r=b.link(dict(self.board,parts={'U1':dict(self.part,**changes)}),[self.row])
            self.assertTrue(r['issues'])
            self.assertNotIn('装配核对',r['text'])

    def test_unknown_group(self):
        for rows in [[self.row]*2,[dict(self.row,qty=3)],[dict(self.row,ref='R2')]]:
            r=b.link(self.board,rows)
            self.assertTrue(r['issues'])
            self.assertNotIn('装配核对',r['text'])

    def test_board_ambiguity(self):
        with patch.object(b.fusion52,'read',return_value={'boards':[self.board]*2}):
            with self.assertRaises(ValueError):b.evidence(dict(board='PCB1'),b'',b'')

    def test_stale(self):
        with patch.object(b,'sessions',return_value=[dict(id='1',title='A')]),patch.object(b,'identify',side_effect=[
            dict(board='A',title='a'),dict(board='B',title='b')]),patch.object(b,'capture') as capture:
            k=b.request(self.br,1,'list','')['items'][0]['key']
            ticket=b.request(self.br,1,'identify',k)['key']
            self.assertIn('error',b.request(self.br,1,'read',ticket))
            self.assertIn('error',b.request(self.br,1,'read',ticket))
            capture.assert_not_called()

    def test_reuse(self):
        extra={'evidence':b.link(self.board,[self.row])}
        msg,lines=t.prompt(self.br,1,extra)
        key=next(k for k,v in lines.items() if '装配核对' in v)
        payload=b.json.dumps(dict(steps=[dict(step=i,ref=key,action='查看 U1 底面封装',check='核对 U1 位号和封装方向') for i in (4,5)]))
        with patch('src.providers.deep42.completion',return_value={'choices':[dict(message=dict(content=payload))]}):
            steps=t.request(self.br,1,msg,extra)['steps']
            self.assertEqual([r.get('ref') for r in steps[3:5]],[key,key])
            with self.assertRaises(ValueError):t.request(self.br,1,msg,{})

    def test_wrong_face_and_partial_bom(self):
        extra={'evidence':b.link(self.board,[self.row])}
        msg,lines=t.prompt(self.br,1,extra)
        key=next(k for k,v in lines.items() if '装配核对' in v)
        payload=b.json.dumps(dict(steps=[dict(step=5,ref=key,action='查看 U1 顶面封装',check='核对 U1 封装方向')]))
        with patch('src.providers.deep42.completion',return_value={'choices':[dict(message=dict(content=payload))]}):
            steps=t.request(self.br,1,msg,extra)['steps']
            self.assertTrue(steps[3]['local'])
            self.assertTrue(steps[4]['local'])
            self.assertIn('底面',steps[4]['action'])
