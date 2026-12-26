import unittest
from types import SimpleNamespace
from .topology import paths,public_paths,validated


class TestTopology(unittest.TestCase):
    def setUp(self):
        self.n={'R1':{'1':'SDA','2':'3V3'},'U1':{'5':'SDA'},'U2':{'3':'SDA'}}
        self.lib=SimpleNamespace(schematic_nets={'B':self.n},purchase_nets={'B':self.n})

    def test_crosscheck(self):
        self.assertEqual(paths(self.lib,'B')[0]['branches'],[['R1','电源']])
        self.lib.purchase_nets={'B':{'U1':{'5':'SDA'},'U2':{'3':'SCL'}}}
        self.assertEqual(paths(self.lib,'B'),[])

    def test_isolate(self):
        self.assertFalse(paths(self.lib,'C'))
        self.assertFalse(paths(None,'B'))

    def test_divider(self):
        self.n.update(R2={'1':'SDA','2':'GND'}, C1={'1':'SDA','2':'GND'})
        hints=paths(self.lib,'B')[0]['hints']
        self.assertIn('分压候选',hints)
        self.assertIn('对地电容，可能滤波',hints)

    def test_hidden(self):
        row=paths(self.lib,'B')[0]
        row['net']='PRIVATE_NAME'
        self.assertEqual(public_paths([row])[0]['net'],'N1')

    def test_false_branch(self):
        data=dict(parts={'Q1':'A','BUZZER1':'B'},paths=[])
        self.assertFalse(validated('{"text":"Q1与BUZZER1构成提示支路"}',data))
        self.assertFalse(validated('{"text":"U33控制"}',data))

    def test_header(self):
        data=dict(parts={'U2':'PM254'},connectors=['U2'],paths=[])
        self.assertFalse(validated('{"text":"处理候选为U2"}',data))
