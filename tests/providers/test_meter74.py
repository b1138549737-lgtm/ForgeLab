import unittest
from src.providers.meter74 import decode


class Meter(unittest.TestCase):
    def test_units(self):
        record=dict(mode='DC',digits='-32.6',unit='mV',clear=True)
        self.assertEqual(decode(record)['candidate'],'-32.6 mV')
        for change in [dict(mode='AC'),dict(unit='A'),dict(clear=1),dict(digits='OL'),dict(digits='12V'),dict(digits='1..2')]:
            self.assertIn('error',decode({**record,**change}))
