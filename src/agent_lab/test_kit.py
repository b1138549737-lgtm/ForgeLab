from unittest import TestCase
from types import SimpleNamespace
from .kit import calculate


class KitTests(TestCase):
    def setUp(self):
        entries=[dict(tag=k,name=k,files=['gerber']) for k in ['B01','B02']]
        rows={e['tag']:[['R','M','10k','0603','C100','2','R1,R2']] for e in entries}
        self.lib=SimpleNamespace(board_index=entries,board_rows=rows)

    def run_plan(self,x=1,y=2):
        return calculate(self.lib,{},dict(B01=x,B02=y))

    def test_quantity(self):
        kit=self.run_plan()
        self.assertEqual((kit['merged'],kit['total']),(1,6))
        self.assertEqual(self.run_plan(0,1)['total'],2)
        self.assertEqual(self.run_plan(0,0)['lines'],[])
        for n in (True,-1,1.5,51):
            with self.assertRaises(ValueError):
                self.run_plan(n)

    def test_distinct(self):
        for i in (1,2,3,4):
            self.setUp()
            self.lib.board_rows['B02'][0][i]=''
            k=self.run_plan()
            self.assertEqual(len(k['lines']),2)
            self.assertTrue(any(r['check'] for r in k['lines']))

    def test_spec(self):
        self.lib.blocks={'P1':'驱动PT4115B89E芯片和2.2寸屏幕'}
        self.lib.board_rows['B01'][0][1]='PT4119E89E'
        self.lib.board_rows['B02'][0][0]='ILI9341-2.8'
        holds=self.run_plan()['holds']
        self.assertTrue(any('PT4115B89E' in h for h in holds))
        self.assertTrue(any('2.2' in h for h in holds))

    def test_light_quantity(self):
        from src.agent_lab.kit import repeated_outputs
        lib=SimpleNamespace(board_index=[dict(tag=t,name=n) for t,n in zip(['a','b','c'],['TouchPad','LedBoard','Lamp_Main'])],
                            blocks={'P1':'主板、触摸板，两路灯板，每路4颗灯珠'},board_rows={'b':[['LED','','','LED','','4']]})
        self.assertEqual(repeated_outputs(lib,{})['b']['qty'],2)
        lib.board_rows['b'][0][5]='3'
        self.assertFalse(repeated_outputs(lib,{}))

    def test_duplicate(self):
        self.lib.board_rows['B01'][0][6]='R1,R1'
        k=self.run_plan()
        self.assertEqual(k['merged'],0)
        self.assertTrue(any('重复' in s for s in k['holds']))

    def test_extras(self):
        self.lib.blocks={'P1':'固定 | M3螺钉 | 37'}
        self.lib.board_rows['B01'][0][1]='ESP32-S3'
        decision={'extras':[dict(text='ESP32模块',kind='外购',quote='ESP32')]}
        kit=calculate(self.lib,decision)
        self.assertEqual([x['kind'] for x in kit['extras']],['外购','防重'])
        self.assertIn('37',kit['extras'][0]['text'])

    def test_exclusions(self):
        self.lib.selection_notes=['两块废板']
        plan=calculate(self.lib,dict(choices=[dict(tag='B01',action='候选',qty=1,reason='test')]))
        self.assertEqual(plan['total'],0)
        self.assertTrue(plan['holds'])


import unittest
class RecoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_fill_only_missing(self):
        from pydantic_ai.models.function import FunctionModel
        from pydantic_ai.messages import ModelResponse, ToolCallPart
        from .kit import recover
        lib=SimpleNamespace(blocks={'P1':'主板一块，灯板两块','M01':'主板','M02':'灯板'},
                            board_index=[{'tag':'B01'},{'tag':'B02'}])
        plan={'choices':[dict(tag='B01',qty=1)]}
        def fake(*args):
            rows=[dict(tag='B01',qty=3,purpose='主板',source='M01'),
                  dict(tag='B02',qty=2,purpose='两块灯板',source='P1-0')]
            return ModelResponse(parts=[ToolCallPart('board_count',dict(rows=rows))])
        await recover(FunctionModel(fake),lib,plan)
        self.assertEqual([x['qty'] for x in plan['choices']],[1,2])
