from io import BytesIO
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch
from zipfile import ZipFile
from .coverage import coverage
from .depth import chase
from .reader import Library
from .research import Research
from .resources import inspect


class DepthTests(IsolatedAsyncioTestCase):
    def test_archive(self):
        buf=BytesIO()
        with ZipFile(buf,'w') as z:
            z.writestr('fw/main.cpp','#include "Display.h"\n#define LED 3\n#define PASSWORD 123\nrun("private data")')
            z.writestr('credentials.h','#define KEY 321')
        result=inspect('fw.zip',buf.getvalue())
        self.assertIn('Display.h',result)
        self.assertIn('LED 3',result)
        for marker in ('private data','123','321'):
            self.assertNotIn(marker,result)

    def test_gaps(self):
        lib=Library()
        lib.add('P',['高压电源'])
        result=coverage(lib,dict(missing=['尚无 BOM','未提供编译环境','执行脚本']))
        self.assertTrue(result['hazard'])
        self.assertEqual(result['questions'][3],['尚无 BOM'])
        self.assertEqual(result['questions'][5],['未提供编译环境'])
        self.assertEqual(sum(map(len,result['questions'])),2)

    async def test_follow_up(self):
        lib=Library()
        lib.links=[]
        t=Research('https://oshwhub.com/example/example',lib)
        for i,path in enumerate(('main.cpp','Clock.h','assembly.md','README.md'),1):
            k=t.register(path,'https://oshwhub.com/'+path,10)
            t.provenance[k]=dict(repo='org/repo')
        with patch('src.agent_lab.research.get',return_value=b'#include "Clock.h"\n') as get:
            await chase(t,['未提供编译环境'])
            self.assertLessEqual(get.call_count,2)
            await t.inspect_attachment('F1')
            self.assertIn('仓库内有同名文件',lib.blocks['F1'])
            count=get.call_count
            await t.inspect_attachment('F1')
            self.assertEqual(count,get.call_count)
