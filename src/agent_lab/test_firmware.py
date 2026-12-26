import unittest
from unittest.mock import patch
from io import BytesIO
from zipfile import ZipFile
from .firmware import scan,finish,check,probe
from .reader import Library

class Programs(unittest.TestCase):
    def setUp(self):
        self.lib=Library()
        self.lib.programs=[]
        self.lib.fw_blobs={}
        self.lib.links=[]

    def test_hex(self):
        self.assertIn('通过',check('.hex',b':0100000001FE\n:00000001FF'))
        for b in (b':0100000001FF\n:00000001FF',b'nothex',b':\n:00000001FF'):
            self.assertEqual(check('.hex',b),'格式异常')

    def test_zip(self):
        buf=BytesIO()
        with ZipFile(buf,'w') as z:
            z.writestr('a/demo.ino','do not upload this code')
            z.writestr('private/main.c','secret')
            z.writestr('bootloader.bin',b'a'*100)
        scan(self.lib,'example.zip',buf.getvalue())
        finish(self.lib,dict(lines=[],title='ESP32'))
        self.assertEqual(len(self.lib.programs),2)
        self.assertIn('分区',self.lib.programs[1]['status'])
        self.assertNotIn('upload',str(self.lib.blocks))
        self.assertEqual(self.lib.fw_blobs['example.zip'],buf.getvalue())

    def test_escape(self):
        buf=BytesIO()
        with ZipFile(buf,'w') as z:z.writestr('../demo.ino','abc')
        with self.assertRaises(ValueError):scan(self.lib,'demo.zip',buf.getvalue())

    def test_empty(self):
        finish(self.lib,dict(lines=[],title='ESP32',downloads=[['demo.bin','']]))
        self.assertFalse(self.lib.fw_plan['tools'])
        self.assertEqual(self.lib.fw_plan['clues'],['demo.bin'])

    def test_author_tools(self):
        scan(self.lib,'firmware.bin',b'123')
        finish(self.lib,dict(lines=['建议使用flash_download_tool烧录'],title='ESP32-C3'))
        self.assertEqual([x['tool'] for x in self.lib.fw_plan['tools']],['Flash Download Tool'])
        self.assertIn('地址表',str(self.lib.fw_plan['notes']))

    def test_arduino_without_download(self):
        finish(self.lib,dict(lines=['使用Arduino进行开发'],title='ESP32'))
        self.assertEqual(self.lib.fw_plan['tools'][0]['tool'],'Arduino')
        self.assertFalse(self.lib.fw_plan['packages'])

    def test_uf2(self):
        block=b'UF2\nWQ]\x9e'+bytes(500)+b'0o\xb1\n'
        self.assertIn('一致',check('.uf2',block))
        self.assertEqual(check('.uf2',block+b'x'),'格式异常')

    def test_probe(self):
        with patch('shutil.which',return_value=None):
            self.assertIn('未发现',probe('ESP-IDF')['env'])
        with patch('shutil.which',return_value='private/path'):
            self.assertNotIn('private',str(probe('ESP-IDF')))
