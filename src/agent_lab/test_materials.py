from unittest import TestCase
from types import SimpleNamespace
from .kit import calculate, classify_extras, amount_of


class MaterialTests(TestCase):
    def setUp(self):
        self.lib = SimpleNamespace(board_index=[dict(tag='B01', name='控制', files=['gerber'])],
            board_rows={'B01':[['driver','TB6612','','模块','','1','U1']]}, blocks={})

    def test_dependency_is_not_a_duplicate(self):
        quote='TB6612控制两个电机'
        items=[dict(kind='外购',text=quote,item=n,ref='P1',quote=quote) for n in ['电机','TB6612']]
        self.assertEqual([x['kind'] for x in classify_extras(self.lib,items)],['外购','防重'])

    def test_amount_needs_source_and_unit(self):
        for token,result in [('两个',(2,'个')),('5V',None),('3个',None),('2件',None)]:
            self.assertEqual(amount_of(dict(amount=token,quote='5V 两个电机 13个垫片')),result)

    def test_unresolved_quantity(self):
        plan=calculate(self.lib,{})
        self.assertEqual(plan['total'],0)
        self.assertEqual(plan['preview'][0]['qty'],1)
        self.assertFalse(calculate(self.lib,{},dict(B01=0))['preview'])

    def test_unsupported_optional(self):
        x=dict(kind='外购',necessity='选配',text='电机',quote='电机')
        self.assertEqual(classify_extras(self.lib,[x])[0]['necessity'],'待核')

    def test_partial_attachment(self):
        from .kit import attachment_rows
        self.lib.blocks={'A1':'名称 · 型号 · 规格 · 封装 · 编码 · 数量 · 位号 · 状态 · 备注\\n灯 · — · 红 · LED · C123 · 60 · LED1,LED2,L'.replace('\\n',chr(10))}
        row=attachment_rows(self.lib)[0]
        self.assertEqual(row['qty'],60)
        self.assertIn('位号不全',row['detail'])

    def test_unfounded_motor(self):
        from .kit import reconcile
        item=dict(item='驱动电机',kind='外购',audit=True,quote='旋转显示',text='驱动电机')
        self.assertEqual(reconcile(self.lib,[item],[]),[])
