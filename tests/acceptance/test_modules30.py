import unittest
from src.agent_lab.auto_modules import validate


class ModuleRules(unittest.TestCase):
    def verify(self,text,quote=None):
        return validate({'B01':'显示板','B02':'主板'}, {'P1':text}, {'items':[
            dict(id='B01',kind='option',feature='显示',needs=['B02','B99'],proof=text,ref='P1',quote=quote or text),
            dict(id='B99',kind='base',feature='假板',ref='P1',quote=text)]})['items']

    def test_dependency(self):
        items=self.verify('显示板必须搭配主板')
        self.assertEqual(len(items),2)
        self.assertEqual(items[0]['needs'],['B02'])
        self.assertEqual(items[1]['kind'],'unknown')

    def test_negation(self):
        self.assertFalse(self.verify('显示板不需要搭配主板')[0]['needs'])

    def test_missing_evidence(self):
        self.assertTrue(all(x['kind']=='unknown' for x in self.verify('主板和显示板','无法核对')))

    def test_no_inferred_dependency(self):
        self.assertFalse(self.verify('主板和显示板')[0]['needs'])
