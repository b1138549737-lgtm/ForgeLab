import unittest,io,zipfile,json
from types import SimpleNamespace as NS
from src.providers.board47 import review,pcb,FAN
from src.providers.tutorial45 import request
from unittest.mock import patch

BOM=("b.csv","位号,型号,封装,数量\nU1,CH32V003F4P6,TSSOP20,1\nR7,1K,0805,1".encode())
def board(refs):
    return ('a.epcb2','\n'.join(json.dumps(h)+'||'+json.dumps(b) for i,r in enumerate(refs)
        for h,b in [({'type':'COMPONENT','id':str(i)},{'layerId':1}),({'type':'ATTR'},{'parentId':str(i),'key':'Designator','value':r})]).encode())

class TestBoard(unittest.TestCase):
    def test_cross(self):
        r=review([BOM,board(['U1','R7'])],FAN)
        self.assertEqual(r['units'],2)
        self.assertIn('顶面1',r['text'])
        self.assertIn('倒灌',str(r['checks']))
        self.assertEqual(review([BOM], 'https://other')['checks'],[])
    def test_missing(self):
        r=review([BOM,board(['U1','R9'])],FAN)
        self.assertIn('仅 PCB · R9',r['text'])
        self.assertIn('仅 BOM · R7',r['text'])
        self.assertIsNone(r['units'])
        self.assertIsNone(review([BOM],FAN)['units'])
    def test_mixed(self):
        with self.assertRaises(ValueError):review([BOM,BOM],FAN)
        with self.assertRaises(ValueError):review([board(['R1','R1'])],FAN)
        with self.assertRaises(ValueError):review([board(['R1']),board(['R2'])],FAN)
    def test_archive(self):
        f=io.BytesIO()
        with zipfile.ZipFile(f,'w') as z:
            z.writestr(*board(['U1','R7']))
            z.writestr('BOM.csv',BOM[1])
            z.writestr('ignored.exe','do not execute')
        self.assertEqual(review([('demo.zip',f.getvalue())],FAN)['units'],2)
    def test_late(self):
        b=NS(state={'id':1,'url':FAN},_snapshot=('风扇',NS(blocks={'P1':'三路风扇调速器。'})))
        extra={'evidence':review([BOM],FAN)}
        p=request(b,1,'',extra)['preview']
        self.assertIn('CH32V003F4P6',p)
        with patch('src.providers.deep42.completion') as call:
            with self.assertRaises(ValueError):request(b,1,p,{})
            call.assert_not_called()
