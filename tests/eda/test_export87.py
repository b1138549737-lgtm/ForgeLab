"""Synthetic fixtures for first import and JSON workspace recovery."""
import json
from unittest import TestCase
from src.eda.coach66 import exported87


class BoardExportTests(TestCase):
    def test_same_reference_separate_boards(self):
        def board(name, side, value):
            return dict(name=name, layers={1:[]}, border='M0 0L5 5Z',
                        points=[dict(ref='C1',side=side,x=1,y=1,pads=[],bom=value)],
                        lines=[dict(refs=['C1'],qty=1,model=value)])
        batch={'B01':[None,None,None,board('main','T','100nF')],
               'B02':[None,None,None,board('display','B','10uF')],
               'B03':[None,None,None,None]}
        result=exported87(batch)
        self.assertEqual(result,exported87(json.loads(json.dumps(batch))))
        self.assertEqual(result['gaps'],['B03'])
        a,b=result['items']
        self.assertEqual([a['tag87'],b['tag87']],['B01','B02'])
        self.assertEqual(a['groups61'][0]['label'],'100nF')
        self.assertEqual(b['groups61'][0]['label'],'10uF')
        self.assertNotEqual(a['fingerprint57'],b['fingerprint57'])
        self.assertFalse(a['links57'][0]['linked'])
