import unittest,json
from src.providers import fusion52 as f

class Evidence(unittest.TestCase):
    def test_history(self):
        rows=[dict(type='notice',version='a9.9.9',files=['x']),dict(type='release',version='a2',files=['x'])]
        self.assertEqual(f.historical({'manifest':rows}),['a2'])
    def test_orphan(self):
        self.assertEqual(f.link({'parts':{}}),[])
    def test_no_cross(self):
        with self.assertRaises(ValueError):f.joint_prompt({'passBoard':False},[],{})
    def test_filter(self):
        self.assertEqual(f.curated(dict(verify='dfu-util出现FEL',usb='保护后',fel='SW6')),dict(fel='SW6'))
    def test_coordinates(self):
        for n in (float('nan'),float('inf'),1e22):
            with self.assertRaises(ValueError):f.point(1,n)
    def test_board_scoping(self):
        pages={}
        for i in ('a','b'):
            pages['SCH',i]=[('META','m',dict(board=i))]
            pages['SCH_PAGE',i]=[('META','m',dict(schematic=i,title=i)),('COMPONENT','x',dict(attrs={'Designator':'SW6','Unique ID':'shared'},x=0,y=0))]
        for i in ('a','b'):
            self.assertEqual([p['page'] for p in f.circuit(pages,i)['shared']],[i])
    def test_empty_record(self):
        d=f.records(b'{"type":"DOCHEAD"}||{"docType":"PCB","uuid":"aa"}|\n{"type":"LINE"}|||')
        self.assertEqual(d[('PCB','aa')],[])
