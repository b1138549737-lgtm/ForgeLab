from pathlib import Path
import unittest,io,zipfile,tempfile
from unittest.mock import patch
from . import knowledge as k
from .range_source import hints,RemoteZip

class LibraryTests(unittest.TestCase):
    def test_limits_and_clear(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(k,'ROOT',Path(folder)),patch.object(k,'MAX_ROWS',2),patch.object(k.manuals,'read',return_value={'snippets':[[1,'demo']]}):
            for x in 'abc':k.lookup((x,''))
            self.assertEqual(k.stats()['count'],2)
            self.assertNotIn('snippets',k.lookup(('a',''),True))
            self.assertTrue(k.lookup(('c',''),True)['cached'])
            self.assertNotIn('snippets',k.lookup(('c','C2'),True))
            self.assertEqual(k.stats(True)['count'],0)

    def test_bytes(self):
        with tempfile.TemporaryDirectory() as folder,patch.object(k,'ROOT',Path(folder)),patch.object(k,'MAX_BYTES',60),patch.object(k.manuals,'read',return_value={'snippets':[[1,'x'*120]]}):
            k.lookup(('chip',''))
            self.assertEqual(k.stats()['count'],0)

    @patch.object(k.products,'fetch',return_value=b'<title>ABC1A | LCSC</title>')
    def test_no_substitution(self,fetch):
        self.assertNotIn('snippets',k.distributor('ABC1','C123'))

    def test_zip_filter(self):
        with zipfile.ZipFile(io.BytesIO(),'w') as z:
            z.writestr('src/main.cpp','// Wire.begin(1,2)\nWire.begin(SDA,SCL);')
            z.writestr('lib/ex.cpp','Wire.begin(3,4)')
            z.writestr('secret.h','#define LED_PIN 1')
            z.writestr('../x.cpp','Wire.begin(1,2)')
            self.assertEqual(hints(z),[['main.cpp L2','Wire.begin(SDA,SCL)']])

    def test_no_other_origin(self):
        with self.assertRaises(ValueError):RemoteZip('https://example.com/input.zip')
