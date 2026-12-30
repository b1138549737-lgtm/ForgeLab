import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import zipfile
from tools.studio64 import release107 as release


class Release110(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name)
        self.folder=self.root/'dist/Studio110'
        self.stage=self.folder/'ForgeLab'
        self.setup=self.folder/'ForgeLab-Setup.exe'
        self.report=self.folder/'SHA256SUMS.json'
        self.archive=self.folder/'ForgeLab-Windows-x64.zip'
        self.app=self.stage/'ForgeLab.exe'
        self.ui=self.stage/'_internal/src/ui'
        self.assets=['frontend107.js','frontend107.css','progress110.js','workshop.html',
                     'project_space.js','studio64.js','bootstrap108.js','home64.html',
                     'guide64.html','components64.js','chat108.css','components64.NOTICE']
        for name in self.assets:
            for folder in (self.ui,self.root/'src/ui'):
                self.write(folder/name,b'asset')
        for name in ['license.occt.txt','license.occt-import-js.txt','occt-import-js.js',
                     'occt-import-js-worker.js','occt-import-js.wasm']:
            for folder in [self.ui/'cad67',self.root/'.forgelab-build/cad67/node_modules/occt-import-js/dist']:
                self.write(folder/name,b'STEP')
        for name,value in [('VERSION',b'0.3.0'),('PREVIEW',b'110')]:
            self.write(self.root/name,value)
            self.write(self.stage/'_internal'/name,value)
        for name in ['frontend107.NOTICE','Python-LICENSE.txt','ForgeLab-LICENSE.txt']:
            self.write(self.stage/'ThirdParty'/name,b'notice')
        self.write(self.root/'LICENSE',b'notice')
        self.write(self.root/'src/ui/frontend107.NOTICE',b'notice')
        self.write(self.root/'examples/eda/interface.json',b'{}')
        self.write(self.stage/'_internal/examples/eda/interface.json',b'{}')
        self.write(self.stage/'_internal/base_library.zip',b'python')
        self.write(self.app,b'fake app')
        self.pack()
        self.run_mock=self.enterContext(patch.object(release.subprocess,'run'))

    def write(self,path,data):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)

    def pack(self):
        with zipfile.ZipFile(self.archive,'w') as z:
            for path in self.stage.rglob('*'):
                if path.is_file():
                    z.write(path,path.relative_to(self.stage).as_posix())
        payload=self.archive.read_bytes()
        self.setup.write_bytes(b'installer'+len(payload).to_bytes(4,'little')+payload)

    def test_checks_both_renderers_and_lifecycle(self):
        release.verify(self.root)
        self.assertEqual([c.args[0] for c in self.run_mock.call_args_list],[
            [str(self.setup),'--verify'],[str(self.setup),'--verify-lifecycle'],
            [str(self.app),'--verify-desktop'],[str(self.app),'--verify-desktop','--classic']])
        report=json.loads(self.report.read_text())
        self.assertTrue(report['isolated_lifecycle_verified'])
        self.assertEqual(report['ui_count'],len(self.assets))
        self.assertEqual(report['desktop_verified'],['shadcn','classic'])

    def test_consistently_packed_wrong_ui(self):
        self.write(self.ui/'progress110.js',b'outdated')
        self.pack()
        with self.assertRaisesRegex(release.ReleaseError,'与源码不一致'):
            release.verify(self.root)
        self.run_mock.assert_not_called()

    def test_custom_license_mismatch(self):
        self.write(self.stage/'ThirdParty/frontend107.NOTICE',b'outdated')
        self.pack()
        with self.assertRaisesRegex(release.ReleaseError,'不匹配'):
            release.verify(self.root)
        self.run_mock.assert_not_called()

    def test_unlisted_data(self):
        for name in ['.env.local','local.DB','_local_imports/file','notes.flbackup','credentials.json',
                     'workspaces-v1.sqlite3-wal','private.key','example.zip','logs/error.log',
                     'notices/image.png','signer.pem','.git/config','.agents/secret.md']:
            with self.subTest(name=name):
                path=self.stage/name
                self.write(path,b'private')
                self.pack()
                with self.assertRaises(release.ReleaseError):
                    release.verify(self.root)
                self.run_mock.assert_not_called()
                path.unlink()

    def test_lifecycle_failure_never_publishes(self):
        self.run_mock.side_effect=[None,subprocess.CalledProcessError(1,'isolated')]
        with self.assertRaises(subprocess.CalledProcessError):
            release.verify(self.root)
        self.assertFalse(self.report.exists())

    def test_classic_unavailable_never_publishes(self):
        self.run_mock.side_effect=[None,None,None,subprocess.TimeoutExpired('classic',180)]
        with self.assertRaises(subprocess.TimeoutExpired):
            release.verify(self.root)
        self.assertFalse(self.report.exists())

    def test_change_after_first_comparison(self):
        def change(*args,**kw):
            self.write(self.root/'src/ui/studio64.js',b'changed during check')
        self.run_mock.side_effect=change
        with self.assertRaisesRegex(release.ReleaseError,'与源码不一致'):
            release.verify(self.root)
        self.assertFalse(self.report.exists())
