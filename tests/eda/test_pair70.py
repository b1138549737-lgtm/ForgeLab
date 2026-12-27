import unittest
from unittest.mock import patch
from src.eda.pair70 import attach, brief, manual


def board(name, nets):
    port=dict(sch={'model':'TEST'},layer=1,matched={},pins={str(i):v for i,v in enumerate(nets,1)})
    return dict(pcb=name,parts={'FPC1':port})


class CrossBoard(unittest.TestCase):
    def compare(self,a,*rest):
        links=[dict(ref="FPC1",issue="",linked=True)]
        attach([a,*rest],a,links)
        return links[0]

    def test_reverse_independent_of_pin_order(self):
        a=board('a',['VCC','GND','ROW','CLK',''])
        b=board('b',['CLK','COL','GND','VCC',''])
        pair=self.compare(a,b)['pair70']
        self.assertTrue(pair['reverse'])
        summary=brief(pair)
        self.assertEqual(summary['unknown'],[3])
        self.assertNotIn('GND',str(summary))
        self.assertNotIn('ROW',str(summary))
        self.assertEqual(summary['matched'],[0,0])

    def test_no_guess(self):
        a=board('a',['A','B','C'])
        b=board('b',['A','B','C'])
        self.assertFalse(self.compare(a,b)['pair70']['reverse'])
        self.assertTrue(self.compare(a,b,board('c',['C','B','A']))['ambiguous70'])
        for nets in [['C','B'],['A','','C'],['A','Z','D']]:
            self.assertNotIn('pair70',self.compare(a,board('b',nets)))
        b['parts']['FPC1']['conflicts']=['1']
        self.assertNotIn('pair70',self.compare(a,b))
        self.assertNotIn('pair70',self.compare(board('a',['GND','GND','B']),board('b',['GND','GND','C'])))

    def test_untrusted_model(self):
        self.assertEqual(manual('https://example.com'),{})

    @patch('src.agent_lab.manual_lookup.read')
    def test_report(self,read):
        read.return_value=dict(status='ok',url='https://www.ti.com/example.pdf',snippets=[[3,'Pin Functions']])
        self.assertEqual(manual('TPS61040DBVR')['pages'],[3])
