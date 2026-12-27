import unittest
from src.providers.tutorial45 import align80,focus80


class FocusTests(unittest.TestCase):
    def setUp(self):
        self.extra=dict(note="请检查 J1", evidence=dict(board66="main",
            groups61=[dict(group=8,valid=True,refs=['J1'])],
            links57=[dict(ref="J1",side="底面")]))
        self.steps=[dict(source="other",ref="P1") for _ in range(7)]

    def test_reconcile(self):
        align80(self.steps,self.extra)
        for step in self.steps[3:5]:
            self.assertEqual(step['focus80']['group'],8)
            self.assertIn("底面",step['source'])
            self.assertTrue(step["local"])
            self.assertNotIn("ref",step)

    def test_do_not_guess(self):
        for note in ["J1 J2","J12",""]:
            self.assertIsNone(focus80(dict(self.extra,note=note)))
        self.extra['evidence']['duplicates62']={'J1':2}
        self.assertIsNone(focus80(self.extra))

    def test_preserve_author(self):
        self.steps[3]['intent62']=dict(warnings=['review'])
        align80(self.steps,self.extra)
        self.assertNotIn('focus80',self.steps[4])
