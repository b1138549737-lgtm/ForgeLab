import unittest
from unittest.mock import patch
from src.eda.multiple import validate,integrate,capture_one
from src.eda.public_board import resolve
from src.agent_lab.reader import Library
from src.agent_lab.trial import BoardRole,Plan,check


class Multiple(unittest.TestCase):
    def test_same_name_not_same_board(self):
        ids=['1'*32,'2'*32]
        entries=[('pcb','https://pro.lceda.cn/editor#id='+'a'*32+',tab=*'+x) for x in ids]
        project,anchors=resolve(entries,True)
        tree=dict(project=project,title='demo',items=[dict(name='A',uuid=x) for x in ids])
        self.assertEqual(len(validate(tree,project,anchors,'demo')),2)
        for invalid in ({'c'*32},set()):
            with self.assertRaises(ValueError):
                validate(tree,project,invalid,'demo')
        with self.assertRaises(ValueError):
            validate(dict(tree,items=tree['items']*2),project,anchors,'demo')

    @patch('src.eda.multiple.live')
    def test_stale_tab(self,live):
        live.invoke.return_value=True
        live.identify.return_value=dict(project='a',uuid='other')
        with self.assertRaises(ValueError):
            capture_one('session','a',dict(name='A',uuid='b'),None)
        self.assertEqual(live.invoke.call_count,1)

    def test_comparison(self):
        from src.eda.multiple import conflicts
        boards=[dict(tag='B02',same=['B03'])]
        self.assertTrue(conflicts('B01、B02、B03 三块板 BOM 不同',boards))
        self.assertFalse(conflicts('B01 与 B02 BOM 不同',boards))

    def test_outline(self):
        from src.eda.interactive import closed_outline
        segments=[[0,0,'L',1,0],[1,0,'L',1,1],[1,1,'L',0,0]]
        self.assertTrue(closed_outline(segments).endswith('Z'))
        with self.assertRaisesRegex(ValueError,'open outline'):
            closed_outline(segments[:2])

    def test_independent(self):
        lib=Library()
        lib.inventory=[];lib.gaps=[];lib.board_tasks=[];lib.boms=[]
        results=[]
        for i in range(1,4):
            item=dict(name='A',uuid=str(i))
            table=[['Designator','Quantity','Comment']]
            if i!=3:
                table.append(['C1','1',str(i)+'uF'])
            results.append(('B0'+str(i),item,dict(target={'board':'A'},layers=[('x',['板框'])],bom=table),
                            {'bom':b'x','gerber':b'y'},[dict(ref='C1',bom='C')],None))
        batch=integrate(lib,results)
        self.assertEqual(len(set(v[0] for v in batch.values())),3)
        self.assertEqual(len(lib.boms),2)
        self.assertEqual(lib.board_index[-1]['groups'],0)
        self.assertNotIn('2uF',lib.blocks['M01'])
        lib.read.update(lib.blocks)
        plan=Plan(findings=[],missing=[],roles=[BoardRole(tag='B01',role='test',quote='2uF')])
        self.assertFalse(check(plan,lib)['roles'])
