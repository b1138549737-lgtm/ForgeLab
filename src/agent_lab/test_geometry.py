from unittest import TestCase
from src.eda.interactive import shape,stage
class Geometry(TestCase):
    def test_arc_chain(self):
        d=shape([0,0,'ARC',90,1,1,-90,2,2,'L',3,3])
        self.assertEqual(d.count('A'),2)
        self.assertIn('L3.0000',d)
    def test_rotated(self):
        self.assertIn('L0.0000 2.0000',shape(['R',0,0,2,3,90]))
    def test_step(self):
        self.assertEqual([stage(s) for s in ['TP3','C6','U3','P1','MX1']],[0,1,2,3,4])

class PolygonPadTests(TestCase):
    def test_require_copper(self):
        from src.eda.interactive import copper_box
        path=[0,0,'L',20,0,20,10,0,10,0,0]
        copper=[[-1,shape([0,0,'L',2,0,2,1,0,1,0,0])]]
        self.assertEqual(copper_box(path,1,.5,0,0,copper),(20,10))
        for x,layer in [(1,[]),(2,copper)]:
            with self.assertRaises(ValueError):
                copper_box(path,x,.5,0,0,layer)

class FabricationTests(TestCase):
    def preview(self,change='',extra=False):
        from io import BytesIO
        from zipfile import ZipFile
        from src.eda.fabrication import board_preview
        data=BytesIO()
        lines=['%FSLAX45Y45*%','%MOMM*%','G01X0Y0D02*','G01X0Y2000000D01*',
               'G01X3000000Y2000000D01*','G01X3000000Y0D01*','G01X0Y0D01*']
        if change:lines[3]=change
        with ZipFile(data,'w') as z:
            z.writestr('outline.gko',chr(10).join(lines))
            z.writestr('Gerber_TopLayer.GTL','top')
            z.writestr('Gerber_BottomLayer.GBL','base')
            if extra:z.writestr('Inner.G1','inner')
        return board_preview(data.getvalue())

    def test_rectangle(self):
        self.assertEqual(self.preview(),dict(width=30,height=20,double_hint=True))

    def test_unknown(self):
        self.assertFalse(self.preview('G02X0Y2000000D01*'))
        self.assertFalse(self.preview(extra=True)['double_hint'])
