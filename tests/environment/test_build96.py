import hashlib
import io
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from src.agent_lab import build96 as build


def project(ini, extra=''):
    f=io.BytesIO()
    with zipfile.ZipFile(f,'w') as z:
        z.writestr('app/platformio.ini',ini)
        if extra:
            z.writestr(extra,'untouched')
    return f.getvalue()


class Build96Tests(unittest.TestCase):
    def test_ambiguous(self):
        with self.assertRaises(ValueError):
            build.check(project('[env:a]\n[env:b]\n'))

    def test_author_default(self):
        p=project('[platformio]\ndefault_envs = b\n[env:a]\n[env:b]\nboard = foo\nlib_deps =\n  one\n  two\n')
        result=build.check(p)
        self.assertEqual(('b',2,'foo',False),(result['env'],result['count'],result['board'],result['known']))

    def test_zip_traversal(self):
        with self.assertRaises(ValueError):
            build.check(project('[env:a]\n','../outside.txt'))

    def test_cannot_run_unreviewed_project(self):
        p=project('[env:lolin_c3_mini]\nextra_scripts = pre:evil.py','evil.py')
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                build.prepare(p,Path(tmp),False)
            self.assertFalse(list(Path(tmp).iterdir()))
        b=build.Build()
        with patch.object(build,'tool',return_value='pio'),patch.object(build.subprocess,'check_output',return_value=b'PlatformIO Core, version 6.1.19'),patch.object(b,'command') as command:
            b.run(p,'retry')
            command.assert_not_called()

    def test_redacted(self):
        for error in ['UnknownPackageError Button2','HTTPClientError','fatal error: foo.h: No such file','unknown']:
            msg,brief=build.diagnosis('C:/private/secret.cpp '+error)
            self.assertNotIn('private',msg+brief)
            self.assertNotIn('secret',msg+brief)

    def test_actual_partition_boundaries(self):
        rows=[(1,2,0x9000,0x5000),(1,0,0xe000,0x2000),
              (0,16,0x10000,0x160000),(0,17,0x170000,0x160000),(1,130,0x2d0000,0x130000)]
        data=b''.join(struct.pack('<HBBII16sI',0x50aa,*row,b'',0) for row in rows)
        table=(data+b'\xeb\xeb'+b'\xff'*14+hashlib.md5(data,usedforsecurity=False).digest()).ljust(3072,b'\xff')
        c3=b'\xe9'+bytes(11)+b'\x05'+bytes(64)
        files={'firmware.bin':c3,'bootloader.bin':c3,'partitions.bin':table,'littlefs.bin':bytes(0x130000)}
        build.verify96(files)
        for k,v in [('firmware.bin',c3+bytes(0x160000)),('partitions.bin',table[1:]),
                    ('littlefs.bin',bytes(1)),('bootloader.bin',c3.replace(b'\x05',b'\x09'))]:
            with self.assertRaises(ValueError):
                build.verify96({**files,k:v})

    def test_project_isolation(self):
        b=build.Build()
        b.key=('A','a')
        b.state={'busy':True,'msg':'private'}
        self.assertNotIn('private',str(b.dispatch(('B','b'),b'','cancel')))
        self.assertFalse(b.stop.is_set())
