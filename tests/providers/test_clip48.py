import unittest,json
from src.providers import clip48 as c
from src.providers.project48 import read_stream
from src.providers.board47 import review,FAN


class Test48(unittest.TestCase):
    def test_url(self):
        self.assertEqual(c.bili('【演示】https://www.bilibili.com/video/BV1Qp6hBuExb/?spm=x&p=3'),'https://www.bilibili.com/video/BV1Qp6hBuExb?p=3')
        with self.assertRaises(ValueError):c.bili('file:///C:/Users/test')
    def test_sub(self):
        rows=c.captions("WEBVTT\n\n00:01.010 --> 00:04.220\n字幕第一条\n\n2\n00:00:07,000 --> 00:00:08,000\n字幕第二条")
        self.assertEqual(len(rows),2)
        self.assertEqual(c.segments(rows,6),[dict(start=1.01,end=4.22,text='字幕第一条')])
    def test_noise(self):
        self.assertEqual(c.segments([[0,1,'测试',.8,-.2]],2),[])
        self.assertEqual(c.segments([[0,1,'重复',.2,-.1]]*5,10),[])
    def test_focus(self):
        rows=[dict(start=i,end=i+1,text='其他') for i in range(300)]
        rows[255]['text']='烧路模式'
        self.assertIn(255,c.candidates(rows,'烧录'))
        self.assertEqual(rows[255]['text'],'烧路模式')
        def fake(*a,**kw):
            return {'choices':[{'message':{'tool_calls':[{'function':{'name':'inspect_frame','arguments':'{"segment":2}'}}]}}]}
        p=c.choose(rows,'烧录','')
        self.assertEqual(c.choose(rows,'烧录',p['preview'],fake)['index'],255)
        with self.assertRaises(ValueError):c.choose(rows,'改变问题',p['preview'],fake)
    def test_stream(self):
        def row(t,v,i='0'):return json.dumps(dict(type=t,id=i))+'||'+json.dumps(v)+'|'
        raw='\n'.join([row('DOCHEAD',dict(docType='FOOTPRINT')),row('COMPONENT',{}),row('DOCHEAD',dict(docType='SCH_PAGE')),
            row('COMPONENT',dict(attrs={'Unique ID':'abc','Designator':'R3'})),row('DOCHEAD',dict(docType='PCB')),
            row('COMPONENT',dict(layerId=1,attrs={'Unique ID':'abc'})),row('ATTR',dict(key='Designator',value='RESET',parentId='0')),
            row('PAD_NET',dict(padNet='NRST'),json.dumps(['PAD_NET','0','1','a'])),
            row('PAD_NET',dict(padNet='GND'),json.dumps(['PAD_NET','0','2','b']))]).encode()
        board,meta=read_stream(raw)
        self.assertEqual(board,{'RESET':'顶面'})
        self.assertEqual(meta['links']['RESET'][0],'R3')
        result=review([('board.epru',raw),('bom.csv','位号,数量,型号,规格,封装\nRESET,1,1206W4F4701T5E,0Ω,R1206'.encode())],FAN)
        self.assertIn('NRST',result['issues'][0])
        with self.assertRaises(ValueError):read_stream(raw+b'\n'+raw)
