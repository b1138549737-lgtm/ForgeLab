"""Synthetic circuit, no project or author files needed."""
import unittest
from src.eda.options59 import circuit, options


class BranchTests(unittest.TestCase):
    def setUp(self):
        self.pads=[]
        self.links=[]
        for ref,pins in {'U1':['A','DIN','B','DOUT'],'R1':['A','GND'],'R2':['B','+5V'],
                         'R3':['DIN','SPI_MOSI'],'R4':['B','GND'],'R5':['A','+5V'],'R6':['DOUT','SPI_MOSI']}.items():
            self.links.append(dict(ref=ref,label='WS2812' if ref=='U1' else ' 0Ω ',side='底面',issue=''))
            self.pads.extend([ref,str(i),2,net] for i,net in enumerate(pins,1))
        self.notes=[dict(quote='底面看主控所在板位于右侧，焊接 R1 R2 R3，WS2812旋转180度',refs=['R1','R2','R3'],ref='P1-1'),
                    dict(quote='主控所在板位于左侧，焊接 R4 R5 R6，WS2812按照丝印',refs=['R4','R5','R6'],ref='P1-2')]
        self.ev=dict(lines=['0Ω · R1,R2,R3,R4,R5,R6'],view59=dict(circuit=circuit(self.pads,self.links)))

    def test_pair(self):
        plan=options(self.notes,self.ev)
        self.assertEqual(plan['branches']['左']['pads']['+5V'],'1')
        self.assertEqual(plan['branches']['右']['pads']['+5V'],'3')
        self.assertTrue(plan['branches']['右']['rotate'])

    def test_incomplete(self):
        self.assertIsNone(options(self.notes[:1],self.ev))
        self.assertIsNone(options(self.notes,dict(self.ev,lines=[])))
        self.assertIsNone(options(self.notes,{}))
        self.notes[0]['uncertain']=True
        self.assertIsNone(options(self.notes,self.ev))

    def test_changed_quote(self):
        self.notes[0]['quote']+='，上面有错误'
        self.assertIsNone(options(self.notes,self.ev))

    def test_wrong_net(self):
        self.pads[5][-1]='+5V'
        self.assertIsNone(circuit(self.pads,self.links))

    def test_duplicate(self):
        self.assertIsNone(circuit(self.pads+[self.pads[0]],self.links))
        self.links[0]['side']='顶面'
        self.assertIsNone(circuit(self.pads,self.links))

    def test_stop_for_unresolved_evidence(self):
        self.assertIsNone(options(self.notes,dict(self.ev,issues=['BOM 待核'])))
        self.notes[1]['quote']=self.notes[1]['quote'].replace('按照','不按照')
        self.assertIsNone(options(self.notes,self.ev))
