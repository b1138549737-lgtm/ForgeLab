import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.ui.workshop import Bridge


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.b = SimpleNamespace(state={'id': 3}, stopper=threading.Event(),
                                 _study=SimpleNamespace(blocks={'P1':'原文'}))
        self.key = 'oc_' + 'sk_' + 'x'*30

    @patch('src.agent_lab.vision.followup')
    def test_revision_scoped_to_question(self, ask):
        ask.return_value='待核实\n出处 P1 · 原文'
        answers=Bridge.revise(self.b,3,self.key,'目标板 B',2)
        self.assertEqual(len(answers),3)
        self.assertEqual(self.b._study.blocks,{'P1':'原文'})
        for rev,expected in [(2,True),(3,False),(None,False)]:
            Bridge.question(self.b,3,self.key,'准备材料','主板',revision=rev)
            self.assertEqual('Pnew0' in ask.call_args.args[1].blocks,expected)

    @patch('src.agent_lab.vision.followup')
    def test_local_only(self, ask):
        for s in ['密码 abc','x@y','', 'x'*1601]:
            self.assertFalse(Bridge.revise(self.b,3,self.key,s))
        self.assertFalse(Bridge.revise(self.b,4,self.key,'板 B'))
        ask.assert_not_called()

    @patch('src.agent_lab.vision.followup')
    def test_interrupt(self, ask):
        self.b.stopper.set()
        self.assertFalse(Bridge.revise(self.b,3,self.key,'主板 B'))
        ask.assert_not_called()
