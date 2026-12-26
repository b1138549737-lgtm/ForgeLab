import io
import unittest
import zipfile
from unittest.mock import Mock, patch
from src.eda.multiple import layer_check
from src.ui.project_window import fetch_attachment


class Acquisition(unittest.TestCase):
    def archive(self, *entries):
        data = io.BytesIO()
        with zipfile.ZipFile(data, 'w') as z:
            for name in entries:
                z.writestr(name,b'test')
        return data.getvalue()

    def test_layer_inventory(self):
        names = ['top.gtl','bottom.gbl','edge.gko','hole.drl']
        self.assertTrue(layer_check(self.archive(*names)))
        self.assertFalse(layer_check(self.archive(*names[:-1],'other/hole.drl')))
        self.assertFalse(layer_check(self.archive(*names[:-1])))
        self.assertFalse(layer_check(b'broken'))

    @patch('time.sleep')
    def test_transient(self, sleep):
        get = Mock(side_effect=[OSError('incomplete'),b'ok'])
        self.assertEqual(fetch_attachment(get,'url',42),b'ok')
        self.assertEqual(get.call_count,2)
        get = Mock(side_effect=ValueError('HTTP 503'))
        with self.assertRaises(ValueError):
            fetch_attachment(get,'url')
        self.assertEqual(get.call_count,2)

    def test_restricted(self):
        for item in ['HTTP 429','HTTP 403','URL','size']:
            get=Mock(side_effect=ValueError(item))
            with self.assertRaises(ValueError):
                fetch_attachment(get,'url')
            self.assertEqual(get.call_count,1)
