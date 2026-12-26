import asyncio
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from src.ui.project_window import target,snapshot
from src.agent_lab.research import Research

class PageTests(unittest.TestCase):
    url='https://oshwhub.com/author/project'
    def raw(self):
        return dict(title='项目',url=self.url,lines=['显示器装配说明和下载材料 '*10],links=['https://github.com/demo/test','https://example.org/private'],clipped=False)

    def test_identity(self):
        for s in ['https://oshwhub.com.example.com/a/b','https://user@oshwhub.com/a/b','http://oshwhub.com/a/b']:
            with self.assertRaises(ValueError):
                target(s)
        with self.assertRaises(ValueError):
            snapshot(self.url,dict(self.raw(),url=self.url+'2'),[])
        with self.assertRaises(ValueError):
            snapshot(self.url,dict(self.raw(),lines=[]),[])

    def test_files(self):
        with TemporaryDirectory() as d:
            p=Path(d)/'bom.csv'
            p.write_text('Designator,Quantity,Value\nR1,1,10K\nR2,1,20K\n',encoding='utf8')
            _,lib,body,preview=snapshot(self.url,self.raw(),[p])
            self.assertIn('10K',body)
            self.assertNotIn(d,preview)
            self.assertEqual(lib.links,['https://github.com/demo/test'])
            research=Research(self.url,lib)
            asyncio.run(research.browse_page())
            self.assertEqual(len(research.log),1)
            self.assertEqual(research.log[0][:2],['W1','read'])

    def test_auto_attachment(self):
        from unittest.mock import patch
        raw=self.raw()
        raw['downloads']=[
            ['fake.csv','https://other.example/attachments/f.csv'],
            ['skip.exe','https://image.lceda.cn/attachments/f.txt'],
            ['key.csv','https://image.lceda.cn/attachments/f.csv?key=test'],
            ['bom.csv','https://image.lceda.cn/oshwhub/project/2024/x.bin']]
        with patch('src.agent_lab.resources.get',return_value=b'Designator,Quantity,Value\nR1,1,10K\nR2,1,20K\n') as get:
            _,lib,body,preview=snapshot(self.url,raw,[])
            get.assert_called_once_with(raw['downloads'][-1][1])
            self.assertIn('10K',body)
            self.assertEqual(lib.boms[0]['bom'][0][2],'10K')
            self.assertNotIn('https://image',preview)
            self.assertTrue(any(k.startswith('A') for k in lib.blocks))

    def test_stop_at_login(self):
        from unittest.mock import patch
        raw=self.raw()
        raw['downloads']=[[f'{n}.xlsx',f'https://image.lceda.cn/attachments/{n}.bin'] for n in range(6)]
        with patch('src.agent_lab.resources.get',side_effect=ValueError('HTTP 403')) as get:
            _,lib,_,preview=snapshot(self.url,raw,[])
            self.assertIn('登录',preview)
            self.assertFalse(any(k.startswith('A') for k in lib.blocks))
            self.assertEqual(get.call_count,1)

class ArchiveHints(unittest.TestCase):
    def test_candidates(self):
        from src.ui.project_window import programming_clues,rar_candidates
        raw=dict(lines=['支持WCHLINK-E和MounRiver Studio2'],downloads=[('PWM_Output.rar','')])
        cards=programming_clues(raw)
        self.assertEqual(len(cards),2)
        self.assertTrue(all(x['hold'] for x in cards))
        with self.assertRaises(ValueError):rar_candidates(b'bad')
