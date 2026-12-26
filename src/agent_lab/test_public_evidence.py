import unittest
from unittest.mock import patch
from types import SimpleNamespace
from src.eda.standard import collect
from .firmware import linked_image
from .flash_review import compare
from .kit import calculate


class PublicEvidence(unittest.TestCase):
    def test_standard(self):
        lib=SimpleNamespace(blocks={},fw_plan={'entries':[dict(chip='RP2040',name='demo.uf2')]})
        url='https://lceda.cn/editor?tracking=ignore#id='
        links=[(url+'a'*32,'定位板'),(url+'b'*32,'PCB-RP2040')]
        collect(lib,links*2)
        self.assertEqual(len(lib.board_index),2)
        self.assertNotIn('tracking',str(lib.board_index))
        compare(lib)
        self.assertEqual(len(lib.fw_plan['boards']),1)
        self.assertEqual(lib.fw_plan['boards'][0]['chips'],[])
        with self.assertRaises(ValueError):
            collect(lib,[('https://other.example/#id='+'a'*32,'X')])

    def test_author_image(self):
        lib=SimpleNamespace(links=['https://github.com/a/b'],fw_blobs={},programs=[])
        raw=dict(lines=['下载固件 demo.bin'])
        hit=(1,2,'dir/demo.bin','url',64)
        with patch('src.agent_lab.resources.repository',return_value=('abc',[hit,hit],False)):
            self.assertIn('未定位',linked_image(lib,raw))
        with patch('src.agent_lab.resources.repository',return_value=('abc',[hit],False)),patch('src.agent_lab.resources.get',return_value=b'x'*64):
            self.assertIn('未验证',linked_image(lib,raw))
        self.assertEqual(lib.fw_blobs['demo.bin'],b'x'*64)

    def test_base(self):
        lib=SimpleNamespace(blocks={'P1':'开发板作为核心板。','P2':'无需焊接R4'},board_rows={'B01':[
            ['H','hdr','','HDR','C44','2','H1,H2'],['R','RM','','0603','C21','1','R4']]},
            board_index=[dict(tag='B01',name='demo',files=['gerber'])])
        plan={'extras':[dict(kind='外购',ref='P1',quote='开发板作为核心板',text='主控开发板')]}
        kit=calculate(lib,plan)
        self.assertEqual(kit['total'],3)
        self.assertTrue(kit['lines'][1]['optional'])
        self.assertEqual(calculate(lib,plan,{'B01':0})['total'],0)
        lib.selection_notes=['排除']
        self.assertEqual(calculate(lib,plan)['total'],0)
