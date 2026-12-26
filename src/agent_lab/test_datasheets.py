from types import SimpleNamespace
import unittest
from .datasheets import sample_read,evidence


class DatasheetTest(unittest.TestCase):
    def test_nested(self):
        self.assertTrue(sample_read('void getCps121(){int a[]={0}; Wire.requestFrom(0x6C,5,true);}'))

    def test_wrong_scope(self):
        self.assertFalse(sample_read('void getCps121(){} void other(){Wire.requestFrom(0x6C,5,true);}'))
        self.assertFalse(sample_read('void getCps121(){Wire.requestFrom(0x6C,50,true);}'))

    def test_no_suffix_guess(self):
        self.assertFalse(evidence(None,'',{'parts':{'U1':'SHT30-DIS-B'}}))

    def test_mismatch(self):
        lib=SimpleNamespace(schematic_nets={'A':{'U1':{'9':'X'}}},purchase_nets={'A':{'U1':{'9':'Y'}}})
        self.assertTrue(evidence(lib,'A',{'parts':{'U1':'ESP32C3FH4'}})[0]['conflict'])

    def test_no_diagram(self):
        lib=SimpleNamespace()
        self.assertFalse(evidence(lib,'',{'parts':{'U1':'ESP32-S3-WROOM-1-N8R8'}})[0]['facts'])
