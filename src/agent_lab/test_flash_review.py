import json
import unittest
from types import SimpleNamespace
from .flash_review import compare,inspect,parse
from src.eda.public_board import resolve
from src.eda.multiple import validate

class Review(unittest.TestCase):
    def test_short_id(self):
        p='a'*32
        b='b'*16
        url='https://pro.lceda.cn/editor#id='+p+',tab=*'+b
        self.assertEqual(resolve([('pcb',url)]),(p,b))
        with self.assertRaises(ValueError):resolve([('pcb',url+'b')])
        tree=dict(project=p,title='demo',items=[dict(uuid=b,name='PCB')])
        self.assertEqual(validate(tree,p,{b},'demo')[0]['uuid'],b)
        with self.assertRaises(ValueError):validate(tree,p,{'c'*16},'demo')

    def test_uf(self):
        b=bytearray(512)
        b[:8]=b'UF2\nWQ]\x9e'
        b[9]=32
        b[24]=1
        b[28:32]=bytes.fromhex('56ff8be4')
        b[-4:]=b'0o\xb1\n'
        self.assertEqual(inspect('.uf2',b)['chip'],'RP2040')
        b[24]=2
        self.assertFalse(inspect('.uf2',b))

    def test_compare(self):
        data=SimpleNamespace(fw_plan=dict(entries=[dict(name='firmware.bin',chip='ESP32-C3')]),board_index=[dict(tag='B01',name='A')],board_rows={'B01':[['ESP32-C3FH4']]})
        compare(data)
        self.assertTrue(data.fw_plan['boards'][0]['candidates'])
        data.board_rows['B01']=[['ESP32-S3']]
        compare(data)
        self.assertIn('冲突',data.fw_plan['boards'][0]['status'])

    def test_partial(self):
        data=SimpleNamespace(fw_plan=dict(entries=[dict(name='app.bin',chip='ESP32-C3')]),board_index=[dict(tag='B01',name='PCB1')],board_rows={},partial_bom_rows={'B01':[['ESP32-C3FH4']]})
        compare(data)
        self.assertEqual(data.fw_plan['boards'][0]['candidates'],['app.bin'])
        self.assertTrue(data.fw_plan['warnings'])
        self.assertEqual(data.board_rows,{})

    def test_variant(self):
        data=SimpleNamespace(fw_plan=dict(entries=[dict(name=n,chip='RP2040') for n in ['a_p20r.uf2','p20r2_via.uf2','x4r.uf2']]),design_names=['PCB-RP2040-IQP20R'])
        compare(data)
        self.assertEqual(data.fw_plan['boards'][0]['candidates'],['a_p20r.uf2'])

    def test_address(self):
        data=[dict(name='firmware.bin',sha='a'),dict(name='partitions.bin',apps=[65536],sha='b')]
        raw=json.dumps([dict(id='I4',settings=['板型=COM10','BAUD=115200'],files=[['firmware.bin','0x8000']])])
        self.assertFalse(parse(raw,{},data))
        res=parse(raw,{'I4':1},data)[0]
        self.assertEqual(res['settings'],['BAUD=115200'])
        self.assertIn('冲突',res['files'][0])
        raw=json.dumps([dict(id='I4',files=[['firmware.bin','0x08000'],['partitions.bin','0x8000']])])
        self.assertIn('重复',parse(raw,{'I4':1},data)[0]['files'][0])

    def test_partition(self):
        b=b'\xaaP\x00\x00\x00\x00\x01\x00'+bytes(64)
        self.assertEqual(inspect('.bin',b)['apps'],[65536])
        self.assertEqual(inspect('.bin',bytes(64)),{})
