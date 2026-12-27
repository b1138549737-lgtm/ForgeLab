from unittest import TestCase
from src.eda.routes72 import collect, select, boost


def part(*nets,model=''):
    return dict(pins={str(i+1):n for i,n in enumerate(nets)},sch=dict(model=model))


class Routes(TestCase):
    def test_alignment_and_filter(self):
        b=dict(art72=[('CANVAS',dict(originX=100,originY=200)),
                      ('VIA',dict(netName='PRIVATE',viaType='NORMAL',centerX=110,centerY=200)),
                      ('FILL',dict(netName='PRIVATE',fillStyle='SOLID',layerId=1,
                                   path=[[100,200,'L',110,200,110,210,100,200]]))],
               parts={p:part('PRIVATE') for p in ('J1','P1','U3')},
               tracks=[[100,200,110,200,1,'PRIVATE'],[110,200,120,200,2,'PRIVATE']])
        view=dict(pads={'J1':[['1',1,0,0]],'P1':[['1',1,1,0]],'U3':[['1',2,2,0]]})
        data=collect(b,view)
        row=data['nets']['PRIVATE']
        self.assertEqual(len(row['areas']),1)
        self.assertEqual(row['vias'],[[1,0]])
        self.assertEqual(row['lines'][-1],[2,1,0,2,0])
        summary=select(data,'J1','J1 第1脚信号到哪')
        self.assertIn('U3.1',str(summary))
        self.assertNotIn('PRIVATE',str(summary))
        self.assertIsNone(select(data,'J1','J1 第2脚信号到哪'))
        b['art72'][0][1]['originX']=400
        self.assertEqual(collect(b,view),{})

    def test_require_converter_and_feedback_topology(self):
        parts=dict(U4=part('SW','GND','FB','VCC','VCC',model='TPS61040DBVR'),
                   L2=part('VCC','SW'),D2=part('OUT','SW'),
                   R1=part('OUT','FB'),R2=part('FB','GND'))
        nets={'SW','GND','VCC','FB','OUT'}
        self.assertEqual(boost(parts,nets)[0]['high'],'R1')
        parts['R2']=part('FB','VCC')
        self.assertFalse(boost(parts,nets))
        parts['R2']=part('FB','GND')
        parts['D2']=part('SW','OUT')
        self.assertFalse(boost(parts,nets))
