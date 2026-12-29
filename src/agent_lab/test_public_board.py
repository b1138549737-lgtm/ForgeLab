import unittest
from unittest.mock import patch
from src.eda.public_board import acquire, resolve, attach
from src.agent_lab.reader import Library

URL='https://pro.lceda.cn/editor#id='+'a'*32+',tab=*'+'b'*32


class PublicBoardTests(unittest.TestCase):
    def test_allowlist(self):
        self.assertEqual(resolve([('pcb',URL)]),('a'*32,'b'*32))
        for items in ([],[('sch',URL)],[('pcb',URL.replace('.cn','.cn.example.org'))],
                      [('pcb',URL),('pcb',URL[:-1]+'c')],[('pcb',URL),('sch',URL.replace('a'*32,'e'*32))]):
            with self.assertRaises(ValueError):
                resolve(items)

    @patch('src.eda.public_board.live')
    def test_cleanup(self,live):
        live.call.return_value={'headless':True,'sessionId':'ours'}
        live.invoke.return_value=False
        with self.assertRaises(ValueError):
            acquire([('pcb',URL)],'board',None)
        live.call.assert_called_with('session','close','--session','ours','--destroy','true')
        live.capture.assert_not_called()

    def test_discrepancy(self):
        lib=Library()
        lib.add('P',['若出现某故障 R1 改为其他阻值。'])
        lib.inventory=[];lib.gaps=[];lib.boms=[];lib.board_tasks=[]
        summary={'target':{'board':'X'},'bom':[['Quantity','Designator'],['1','R1']], 'layers':[('root',['板框'])]}
        label,gap=attach(lib,summary,[dict(ref='R2',bom='物料行无法唯一定位，请人工复核')])
        self.assertEqual(lib.conditions[0]['refs'],['R1'])
        self.assertIn('R2',gap)
        self.assertIn('R1',gap)
        self.assertTrue(lib.gaps[0]['hold'])
        self.assertTrue(any(k.startswith('E') for k in lib.blocks))

class VisibleEditorTests(unittest.TestCase):
    @patch('src.eda.live.sessions')
    @patch('src.eda.live.identify')
    @patch('src.eda.live.invoke')
    def test_exact_copy(self,invoke,identify,sessions):
        from src.eda.public_board import EditorProblem,matching_editor
        ids={'a'*16,'b'*32}
        sessions.return_value=[dict(id='one')]
        identify.return_value=dict(uuid='a'*16,project='c'*64,title='demo')
        invoke.return_value=dict(project='c'*64,title='demo',items=[dict(uuid=u,name=u) for u in ids])
        self.assertEqual(matching_editor('x',ids,'demo')[0],'one')
        with self.assertRaisesRegex(EditorProblem,'工程名与作者原名不一致'):
            matching_editor('x',ids,'demo2')
        with self.assertRaisesRegex(EditorProblem,'无法自动确认'):
            matching_editor('x',{'a'*16},'demo')
        sessions.return_value.append(dict(id='two'))
        with self.assertRaisesRegex(EditorProblem,'多份匹配'):
            matching_editor('x',ids,'demo')
