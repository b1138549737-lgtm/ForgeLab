from unittest import TestCase
from src.eda.standard_local import parse
import json


class StandardLocal(TestCase):
    def csv(self,rows):
        text='Name\tDesignator\tQuantity\tFootprint\tManufacturer Part\tSupplier Part\n'+rows
        return parse('board.csv',text.encode('utf16'))['lines']

    def test_standard(self):
        rows=self.csv('USB\tUSBTYPE-C1\t1\tUSB-C\t\t\nRST\tUSW1\t1\tSW\tK2\tC115357')
        self.assertFalse(rows[0]['complete'])
        self.assertTrue(rows[1]['complete'])

    def test_reject(self):
        for ref in ['R1,R1','R1-R2','USBTYPE-C1']:
            with self.assertRaises(ValueError):
                self.csv('x\t'+ref+'\t2\tFP\tX\tC123')

    def test_json(self):
        def text(kind,value):
            return '~'.join(['TEXT',kind]+['0']*8+[value])
        shape='LIB~0~0~package`0603`#@$'+text('P','R1')+'#@$'+text('N','10K')
        o=dict(head=dict(docType='3'),shape=[shape])
        self.assertEqual(parse('pcb.json',json.dumps(o).encode())['lines'][0]['name'],'10K')
        o['shape']*=2
        with self.assertRaises(ValueError):parse('pcb.json',json.dumps(o).encode())
