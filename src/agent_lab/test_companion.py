import unittest
from unittest.mock import patch
from . import vision
from .reader import Library
from .kit import repeated_outputs


class CompanionTest(unittest.TestCase):
    def test_no_design(self):
        self.assertEqual(repeated_outputs(Library(), {}), {})

    @patch.object(vision, 'ask')
    def test_sources(self, ask):
        lib = Library()
        lib.blocks['P1'] = '原文型号是CPS121'
        ask.return_value = ('{"answer":"请核对型号","ref":"P1","quote":"CPS121"}', '')
        answer = vision.followup('', lib, '准备材料', '什么型号', None,
                                 [None, ['它是什么', '无出处']], 1)
        self.assertIn('出处 P1', answer)
        self.assertNotIn('它是什么', ask.call_args.args[2])
        lib.blocks.clear()
        self.assertNotIn('出处 P1', vision.followup('', lib, '准备材料', '用途', None,
                                               [['什么型号', answer]], 1))
        self.assertIn('什么型号', ask.call_args.args[2])
