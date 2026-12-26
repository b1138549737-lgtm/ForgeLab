from pathlib import Path
from types import SimpleNamespace
from tempfile import TemporaryDirectory
import unittest
import os
from src.ui.project_space import Projects,encode,decode

@unittest.skipUnless(os.name=='nt','Windows DPAPI')
class ProjectsTest(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path=Path(tmp.name)/'test.db'
        self.projects=Projects(self.path)
        self.bridge=SimpleNamespace(state=dict(id=1,title='模拟项目',url='https://oshwhub.com/test/example',groups=[[{}]],busy=False),_snapshot=('demo',SimpleNamespace(pics={'I1':'pic'},fw_blobs={'fw.bin':b'binary'},packages={'A':b'zip'},secret='discard'),'',''))
        self.ui=dict(pos=3,stage=0,verified=1,done=['part'],notes=['note-private'],seq=1)

    def test_restart(self):
        key=self.projects.save(self.bridge,1,'',self.ui)
        self.assertNotIn(b'note-private',self.path.read_bytes())
        p=Projects(self.path)
        b=SimpleNamespace(state=dict(id=10))
        r=p.open(b,key)
        self.assertEqual(r['data']['id'],11)
        self.assertEqual(r['ui']['verified'],1)
        self.assertEqual(r['pictures']['I1'],'pic')
        self.assertEqual(b._snapshot[1].fw_blobs['fw.bin'],b'binary')
        self.assertNotIn('secret',vars(b._snapshot[1]))
        self.assertEqual(b._packs['A'],b'zip')

    def test_revision(self):
        a=self.projects.save(self.bridge,1,'',self.ui)
        self.projects.save(self.bridge,1,a,dict(self.ui,seq=3))
        with self.assertRaises(ValueError):self.projects.save(self.bridge,1,a,dict(self.ui,seq=2))
        b=self.projects.save(self.bridge,1,'',self.ui)
        self.assertNotEqual(a,b)
        self.assertEqual(len(self.projects.listing()),2)
        with self.assertRaises(ValueError):self.projects.save(self.bridge,1,a,dict(self.ui,seq=4))

    def test_failure(self):
        with self.assertRaises(ValueError):decode(encode({'hello':'test'})[:-12])
        with self.assertRaises(ValueError):self.projects.save(self.bridge,1,'',dict(self.ui,pos=8))
        self.bridge.state['busy']=True
        with self.assertRaises(ValueError):self.projects.save(self.bridge,1,'',self.ui)

    def test_no_swap(self):
        a=self.projects.save(self.bridge,1,'',self.ui)
        self.bridge.state['id']=2
        with self.assertRaises(ValueError):self.projects.save(self.bridge,2,a,dict(self.ui,seq=9))
