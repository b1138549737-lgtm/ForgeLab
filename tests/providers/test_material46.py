import json, io, zipfile, unittest
from types import SimpleNamespace as NS
from unittest.mock import patch
from src.providers import material46 as m, tutorial45 as t, vendor46 as v, companion44 as c


class Test46(unittest.TestCase):
    def setUp(self):
        self.lib=NS(blocks={'P1':'蓝牙音箱播放声音。'},pics={'I1':'data:image/jpeg;base64,AAAA'})
        self.b=NS(_snapshot=('音箱',self.lib),state={'id':1,'url':'https://oshwhub.com/a/b'})

    def test_archive(self):
        buf=io.BytesIO()
        with zipfile.ZipFile(buf,'w') as z:
            for i in range(50):z.writestr(f'{i}.bin',b'123')
            z.writestr('main.c','GPIOA; TIM1;\n#define TEST 42\n')
            z.writestr('password.c','GPIOB')
        m.deepen(self.lib,'fw.zip',buf.getvalue())
        report=self.lib.reports46[0]
        self.assertEqual(report['files'],52)
        self.assertIn('TIM1',str(report))
        self.assertNotIn('GPIOB',str(report))

    def test_image(self):
        with patch('src.providers.deep42.completion') as call:
            call.return_value={'choices':[{'message':{'content':'{"I1":"图中有按键","I2":"图中有外壳"}'}}]}
            self.assertEqual(len(m.see(self.b,1,['I1'])['rows']),1)
            for ids in [[],['I2'],['I1','I1']]:
                with self.assertRaises(ValueError):m.see(self.b,1,ids)
            call.assert_called_once()

    def test_preview(self):
        extra=dict(note='模拟反馈喇叭无声',vision='图中有按键')
        text=t.request(self.b,1,'',extra)['preview']
        chat=c.prepare(self.b,1,dict(step=6,done=0,q='下一步做什么',version='',material46=extra))
        for s in (text,chat.prompt):
            self.assertIn('模拟反馈喇叭无声',s)
            self.assertIn('图中有按键',s)
        with patch('src.providers.deep42.completion') as call:
            with self.assertRaises(ValueError):t.request(self.b,1,text,{'note':'改过了'})
            call.assert_not_called()

    def test_services(self):
        for k in v.SERVICES:
            with patch('src.providers.vendor46.HTTPSConnection') as http:
                self.b._keys46={}
                with self.assertRaises(ValueError):v.send(self.b,k,'abc',40)
                http.assert_not_called()
                self.b._keys46={k:'dummy'}
                self.b._models47={k:'demo-id' for k in v.SERVICES if not v.SERVICES[k][2]}
                r=http.return_value.getresponse.return_value
                r.status=200
                r.read.return_value=b'{}'
                v.send(self.b,k,'abc',40)
                self.assertEqual(http.call_args.args[0],v.SERVICES[k][0])
                self.assertEqual(json.loads(http.return_value.request.call_args.args[2])['model'],v.SERVICES[k][2] or 'demo-id')
