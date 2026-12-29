import unittest
from src.agent_lab.firmware import download_hints97


class HintsTest(unittest.TestCase):
    def test_route_mentions(self):
        for line, expected in [
            ('网页烧录', ['web']),
            ('不支持网页烧录', []),
            ('本板无需烧录。', ['skip']),
            ('无需烧录器', []),
            ('用WCH-LinkE烧录', ['WCHLINKE', 'probe']),
            ('支持DFU和ST-Link', ['STLINK', 'dfu', 'probe']),
        ]:
            with self.subTest(line=line):
                self.assertEqual(download_hints97([line]), expected)
