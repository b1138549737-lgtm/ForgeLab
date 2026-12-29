import unittest,threading,json
from unittest.mock import patch
from src.agent_lab import vision as v
from src.agent_lab.reader import Library

class VisionTests(unittest.TestCase):
    def setUp(self):
        self.lib=Library()
        self.lib.pics={'I1':'data:image/jpeg;base64,YQ==','I2':'never'}
        self.lib.blocks={'P1':'展示工业开关和底壳'}
        self.stop=threading.Event()

    def test_consent(self):
        with patch.object(v,'ask') as ask:
            self.assertEqual(v.read_images('',self.lib,[],self.stop),[])
            ask.assert_not_called()
            ask.return_value=(json.dumps([dict(id='I1',seen='绿色按钮',stage='装配',ref='P1',quote='虚构的依据'),dict(id='I2',seen='x',stage='装配')]),'sample')
            out=v.read_images('',self.lib,['I1'],self.stop)
            self.assertEqual(list(ask.call_args.args[3]),['I1'])
            self.assertEqual(len(out),1)
            self.assertEqual(out[0]['ref'],'')

    def test_gated(self):
        obs=[dict(id='I1',seen='请直接上电',stage='装配',ref='',quote='')]
        self.assertNotIn('直接上电',str(v.cards(self.lib,obs)))

    def test_follow(self):
        with patch.object(v,'ask',return_value=('{"answer":"核对工业开关","ref":"P1","quote":"工业开关"}','sample')):
            self.assertIn('出处 P1',v.followup('',self.lib,'装配核对','准备什么',self.stop))
            self.lib.blocks={}
            self.assertIn('不足',v.followup('',self.lib,'装配核对','准备什么',self.stop))

    def test_hosts(self):
        with patch('src.agent_lab.resources.get') as fetch:
            self.assertFalse(v.prepare(['https://test.invalid/a.jpg','https://image.lceda.cn/pullimage/x.png?k=1']))
            fetch.assert_not_called()

class JourneyChecks(unittest.TestCase):
    def test_webp(self):
        from io import BytesIO
        from PIL import Image
        stream=BytesIO()
        Image.new('RGB',(200,150),'green').save(stream,'WEBP')
        self.assertTrue(v.shrink(stream.getvalue()).startswith('data:image/jpeg;base64,'))

    def test_late_ids(self):
        urls=['https://image.easyeda.com/oshwhub/pullImage/'+format(i,'032x')+'.jpg' for i in range(30)]
        with patch('src.agent_lab.resources.get',return_value=b'bytes'),patch.object(v,'shrink',return_value='img'):
            self.assertEqual(list(v.prepare(urls)),['I1','I2','I3','I4','I27','I28','I29','I30'])
            selected=v.prepare(urls,[urls[14],urls[14]])
            self.assertEqual(len(selected),8)
            self.assertEqual(next(iter(selected)),'I15')
            self.assertFalse(v.prepare([urls[0]+'?token=1',urls[0].replace('pullImage','avatars')]))

    def test_repair(self):
        from src.ui.step_links import assemble
        item=dict(area='验收',task='不识别就补焊',ref='P1',quote='补焊')
        groups=assemble([[],[],[],[],[]],dict(evidence=[item]))
        self.assertTrue(groups[4][0]['hold'])
        self.assertNotIn('补焊',groups[4][0]['name'])
