import json
import unittest
from src.agent_lab.joint_review import inspect_joint

PIC='data:image/jpeg;base64,/9j/2Q=='
META=dict(board='demo',ref='FPC1',side='B',layer='B',pads=12,path='PRIVATE')

class ReviewTests(unittest.TestCase):
    def check(self,status='unclear',seen='有遮挡'):
        def stub(key,model,prompt,images,event):
            self.assertNotIn('PRIVATE',prompt)
            self.assertEqual(images,{'I1':PIC,'I2':PIC})
            return json.dumps(dict(status=status,seen=seen,unknown='中间引脚',retake='侧拍')),model
        return inspect_joint('test',META,PIC,PIC,stub)

    def test_scope(self):
        self.assertEqual(self.check()['status'],'需要补拍')

    def test_untrusted(self):
        with self.assertRaises(ValueError):
            self.check('pass')
        for text in ['放心上电','未发现缺陷','可以补焊']:
            self.assertIn('无法核实',self.check('visible',text)['seen'])

    def test_no_send(self):
        self.assertIn('error',inspect_joint('',META,PIC,PIC,self.fail))
        with self.assertRaises(ValueError):
            inspect_joint('test',META,PIC,'bad',self.fail)
