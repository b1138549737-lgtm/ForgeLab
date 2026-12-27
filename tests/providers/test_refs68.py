import unittest

from src.providers.companion44 import _clean_refs68


class CitationTests(unittest.TestCase):
    def test_preserve_mpn(self):
        refs = {'P4054-4': '', 'B3-1': ''}
        text = 'U1 是 TP4054-4.2-SOT25R，详见（B3-1）。'
        self.assertEqual(_clean_refs68(text, refs), 'U1 是 TP4054-4.2-SOT25R，详见原文。')
        self.assertEqual(_clean_refs68('A4-5，P4054-4-SOT', refs), 'A4-5，P4054-4-SOT')
        self.assertEqual(_clean_refs68('[P4054-4、B3-1]', refs), '原文')
