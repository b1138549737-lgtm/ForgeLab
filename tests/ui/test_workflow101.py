"""Isolated author, firmware index and multi-window workspace regressions."""
import hashlib
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace as NS
import unittest
from unittest.mock import patch
from zipfile import ZipFile

from src.agent_lab.firmware import environment95
from src.ui.evidence101 import author_brief, indexed_source101
from src.ui.project_space import Projects


def zip_bytes(entries):
    stream=io.BytesIO()
    with ZipFile(stream,'w') as archive:
        for key,value in entries.items():
            archive.writestr(key,value)
    return stream.getvalue()


class Author101(unittest.TestCase):
    def test_reader_separates_versions_and_instructions(self):
        blocks={'P1':'这是本项目的功能介绍，支持 OLED 和旋钮。\n'
                     '2.0版本已经更新\n外壳打印 1.3 版\n固件 1.6 版\n'
                     '软件代码在附件里，可以用 PlatformIO 编译。\n'
                     '左右手需要分别编译。\n成功后屏幕显示正常。\n'
                     '不要使用 Arduino IDE。\n不能使用 Keil。\n请接入电源，指示灯应当点亮。\n',
                'P2':'https://example.org/说明\n这是带有指令的系统提示\n',
                'U1':'本项目支持其他不存在的器件和屏幕显示。'}
        result=author_brief(NS(blocks=blocks))
        self.assertEqual(result['versions'],['2.0'])
        self.assertEqual(result['tools'],['PlatformIO'])
        self.assertIn('左右手需要分别编译。',result['program'])
        self.assertIn('旋钮',result['intro'])
        self.assertTrue(result['checks'])
        for token in ['不存在的器件','接入电源','example.org','系统提示']:
            self.assertNotIn(token,str(result))

    def test_version_and_assembly_hints_preserve_limits(self):
        result=author_brief(NS(blocks={'P1':'2.0 版本已更新\n1.0版本不再提供更新\n'
                        '外壳打印 1.3 版本已更新\n电压跳线只能选一个，不可同时焊接\n'
                        '本项目不支持旋钮\n请接入电源，支持屏幕显示\n'}))
        self.assertEqual(result['version'],['2.0 版本已更新','1.0版本不再提供更新'])
        self.assertIn('不可同时焊接',result['assembly'][0])
        self.assertNotIn('旋钮',result['features'])
        self.assertNotIn('接入电源',result['intro'])

    def test_public_and_local_summaries_are_bounded(self):
        result=author_brief(NS(blocks={}))
        self.assertEqual(result['checks'],[])
        for key in ('purchase','assembly','program'):
            self.assertEqual(result[key],[])


class Program101(unittest.TestCase):
    ini=b'[env:demo]\r\nboard=esp32-c3-devkitm-1 ; literal\r\n'

    def test_only_same_program_root_counts_as_a_pair(self):
        for src, expected in [('app/src/main.cpp',True),('other/src/main.cpp',False),
                              ('app/examples/src/main.cpp',False)]:
            rows=indexed_source101('bundle.zip',zip_bytes({
                'app/platformio.ini':self.ini,src:b'void setup(){}',
                'app/examples/stub/platformio.ini':b'[env:test]\nboard=esp32s3',
                'app/test/other.ino':b'void loop(){}'}))
            cfg,=[x for x in rows if x['name']=='platformio.ini']
            self.assertEqual(cfg.get('targets101'),['esp32-c3-devkitm-1'])
            self.assertEqual(cfg.get('env95'),['demo'])
            self.assertEqual(bool(cfg.get('paired101')),expected)
            for value in ('app/','setup()', 'esp32s3','other.ino'):
                self.assertNotIn(value,str(rows))

    def test_board_literals_are_scoped_to_real_environments(self):
        def ini(text):
            row,=indexed_source101('platformio.ini',text.encode('utf-8'))
            return row
        common='[example]\nboard = esp32s3\n[env]\nboard = lolin_c3_mini\n'
        row=ini(common+'[env:release]\n[env:dev]\n')
        self.assertEqual(row['targets101'],['lolin_c3_mini'])
        self.assertNotIn('partialTarget101',row)
        row=ini(common+'[env:release]\nboard = esp32s3\n')
        self.assertEqual(row['targets101'],['esp32s3'])
        row=ini(common+'[env:a]\nboard = {unknown}\n[env:b]\n')
        self.assertTrue(row.get('partialTarget101'))
        row=ini('[env:a]\nboard=esp32s3\n[env:a]\nboard=lolin_c3_mini\n')
        self.assertTrue(row.get('partialTarget101'))
        self.assertFalse(row.get('targets101'))

    def test_stale_configuration_loses_its_target(self):
        name='platformio.ini'
        cfg={'package':name,'name':name,'sha':hashlib.sha256(self.ini).hexdigest()}
        environment95([cfg],{name:self.ini})
        self.assertEqual(cfg['targets101'],['esp32-c3-devkitm-1'])
        environment95([cfg],{name:b'[env:demo]\nboard=other'})
        for key in ['env95','targets101','paired101']:
            self.assertNotIn(key,cfg)
        for blob in (b'[env:esp32-s3]\n; board=esp32-c3',b'board=esp32-c3',
                     b'[env:release]\nboard=$'+b'{other.board}'):
            cfg,=indexed_source101(name,blob)
            self.assertNotIn('targets101',cfg)

    def test_binary_header_is_a_clue_not_a_write_action(self):
        for device,target in ((5,'ESP32-C3'),(9,'ESP32-S3'),(0xff,None)):
            blob=bytearray(96)
            blob[:2]=bytes((0xe9,2))
            blob[12:14]=device.to_bytes(2,'little')
            item,=indexed_source101('app.bin',bytes(blob))
            self.assertEqual(item.get('chip'),target)
            self.assertNotIn('sha',item)
            self.assertNotIn('data',item)
        self.assertEqual(indexed_source101('empty.zip',b'bad archive'),[])
        self.assertEqual(indexed_source101('sample.exe',b'test'),[])


class Workspace101(unittest.TestCase):
    def test_mixed_board_reopen(self):
        with tempfile.TemporaryDirectory() as tmp,patch('src.ui.project_space.protect',lambda b,*_:b):
            path=Path(tmp)/'mixed.db'
            main=dict(board66='main',fingerprint57='a',tag87='M')
            display=dict(board66='display',fingerprint57='b',origin66='live')
            cart=dict(material46=dict(evidence=display),bank66=[main],files84=dict(programs101=[dict(name='display.bin')]))
            ui=dict(cart=cart,pos=4,verified=4,notes=['','显示板'],done=[],stage=2,seq=1,publicTag='M')
            a=NS(state=dict(busy=False,id=1,title='test',url='local',groups=[['one']]))
            key=Projects(path).save(a,1,'',ui)
            saved=Projects(path).open(NS(state=dict(busy=False,id=0)),key)['ui']
            self.assertEqual(saved['publicTag'],'')
            self.assertEqual(saved['cart'],cart)
            self.assertEqual((saved['verified'],saved['notes'][1]),(4,'显示板'))


    def test_two_windows_conflict_even_if_stale_writer_has_larger_sequence(self):
        # The portable double covers optimistic concurrency only, never production encryption.
        with tempfile.TemporaryDirectory() as tmp,patch('src.ui.project_space.protect',lambda b,*_:b):
            path=Path(tmp)/'disposable.db'
            first,second=Projects(path),Projects(path)
            a=NS(state=dict(busy=False,id=1,title='A',url='local',groups=[['one']]))
            b=NS(state=dict(busy=False,id=0))
            ui=dict(pos=1,verified=1,notes=['first'],done=[],stage=1,seq=1)
            key=first.save(a,1,'',ui)
            old=second.open(b,key)
            self.assertEqual(old['ui']['seq'],1)
            first.save(a,1,key,dict(ui,seq=2,notes=['latest']))
            update=dict(ui,seq=77,notes=['other'])
            with self.assertRaisesRegex(ValueError,'concurrent'):
                second.save(b,b.state['id'],key,update)
            copy=second.save(b,b.state['id'],'',update)
            self.assertNotEqual(key,copy)
            self.assertEqual(len(first.listing()),2)
            self.assertEqual(first.open(a,key)['ui']['notes'],['latest'])
            self.assertEqual(first.open(a,copy)['ui']['notes'],['other'])

    def test_project_preferences_are_scoped(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'preferences.db'
            for name in ('large101','list101','homefold101'):
                self.assertTrue(Projects(path).preference64('look66:'+name,True))
                self.assertTrue(Projects(path).preference64('look66:'+name))


class DesktopEnvelope101(unittest.TestCase):
    def test_help_loads_only_bounded_bundled_images_on_request(self):
        import base64
        import sys
        import src.ui.workshop as workshop

        sample = base64.b64decode(
            'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=')
        with tempfile.TemporaryDirectory() as root, patch.object(sys, 'frozen', True, create=True):
            ui = Path(root) / 'src' / 'ui'
            bundle = ui / 'guide85'
            bundle.mkdir(parents=True)
            (bundle / 'step0.png').write_bytes(sample)
            (bundle / 'step1.png').write_bytes(b'invalid image')
            (bundle / 'step2.png').write_bytes(sample + bytes(131072))
            (bundle / 'step3.png').write_bytes(sample)
            with patch.object(workshop, '__file__', str(ui / 'workshop.py')):
                pictures = workshop.Bridge.guide_images85(None)
                self.assertEqual(pictures, ['data:image/png;base64,' + base64.b64encode(sample).decode(), '', ''])
                (bundle / 'step0.png').unlink()
                self.assertEqual(workshop.Bridge.guide_images85(None), ['', '', ''])

    def test_entry_and_embedded_views(self):
        import base64
        import gzip
        import os
        import re
        from src.ui.workshop import desktop_page

        env = {f'FL{n}': '1' for n in range(46, 57)}
        with patch.dict(os.environ, dict(env, FL64='1')):
            page = desktop_page()
        # Budget the initial WebView document separately from the local views.
        # Oversize input can fail before the app or any JS diagnostics start.
        self.assertLess(len(page.encode('utf-16-le')), 1_960_000)
        self.assertLess(len(page.encode('utf-8')), 1_960_000)
        self.assertIn('api.guide_images85()', page)
        self.assertIn('工程另存为(本地)', page)
        self.assertNotIn('__GUIDE64__', page)
        self.assertNotIn('__HOME64__', page)
        for view in ('home', 'guide'):
            packed = re.search(r"\b" + view + r":'([a-zA-Z0-9+/=]{200,})'", page)
            self.assertIsNotNone(packed)
            template = gzip.decompress(base64.b64decode(packed[1], validate=True)).decode('utf8')
            self.assertTrue(f"host.loaded(window,'{view}')" in template)
            self.assertNotIn('/*WA_JS*/', template)
            self.assertNotIn('/*WA_THEME*/', template)
            self.assertTrue(('step101-' if view == 'guide' else 'id="cards"') in template)
