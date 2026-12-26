import unittest
from unittest.mock import patch
from src.agent_lab.assembly33 import summarize, read_models, inspect_photos, cylinders
import struct


class Assembly(unittest.TestCase):
    def test_stl(self):
        blob=bytes(80)+struct.pack('<I12fH',1,0,0,1,1,2,3,3,2,3,3,5,3,0)
        m=read_models('top.stl',blob)[0]
        self.assertEqual(m['size'],[2,3,0])
        self.assertNotEqual(m['unit'],'mm')
        self.assertEqual(read_models('bad.stl',blob[:-1]),[])

    def test_invalid(self):
        with self.assertRaises(ValueError):summarize('bad',[[[0,0,float('nan')]]],'mm')

    def test_unit(self):
        self.assertEqual(cylinders(b'ISO-10303-21;'),[])

    @patch('src.agent_lab.assembly33.ask')
    def test_photo_id(self,ask):
        ask.return_value=('[{"id":"I9","kind":"other","visible":"abc","check":"abc"}]','test')
        self.assertEqual(inspect_photos('',{'I1':'x'},{},None),[])
