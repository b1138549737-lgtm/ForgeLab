import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from src.ui.project_space import Projects, encode, validate


def host(name, n=1):
    return NS(state=dict(busy=False,id=n,title=name,url='local',groups=[[dict(name='R1')],[],[],[],[]]))


def snapshot(**changes):
    return dict(dict(pos=6,verified=1,stage=4,seq=1,notes=[None,'说明'],done=['R1'],guided=False),**changes)


class State110(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        stub=patch('src.ui.project_space.protect',lambda data,*_:data)
        stub.start()
        self.addCleanup(stub.stop)
        self.store=Projects(Path(self.tmp.name)/'state.db')
        self.live=host('live')
        self.key=self.store.save(self.live,1,'',snapshot())
        self.other=host('second',3)
        self.second=Projects(self.store.path).save(self.other,3,'',snapshot())

    def test_sparse_and_old_fields(self):
        ui=snapshot()
        del ui['guided']
        validate(ui)
        for name,value in [('guided',1),('pos',True),('verified',8),('stage',-1),('seq',2**53),
                           ('notes',['']*8),('notes',[{}]),('additions',[1]),('done',[False]),
                           ('incidentLog',[None]),('boardWork',{'A':dict(checks='bad')}),
                           ('cart',[]),('cart',dict(material46=[])),('cart',dict(bank66=[1])),
                           ('publicTag',{}),('kit','invalid')]:
            with self.subTest(name=name,value=value),self.assertRaises(ValueError):
                validate(snapshot(**{name:value}))

    def check_original(self,original):
        self.assertIs(self.live.state,original)
        self.assertEqual(vars(self.live),dict(state=original))
        self.assertEqual(self.store.current,(self.key,1))
        self.assertEqual(self.store.last_seq,1)
        self.store.save(self.live,1,self.key,snapshot(seq=2,notes=['still writable']))

    def test_failed_preparation_does_not_replace_live_state_or_key(self):
        original=self.live.state
        def fail(pending,result):
            self.assertEqual(pending.state['title'],'second')
            self.assertEqual(result['ui']['pos'],6)
            raise RuntimeError('index unavailable')
        with self.assertRaises(RuntimeError):
            self.store.open(self.live,self.second,prepare=fail)
        self.check_original(original)

    def test_failed_timestamp_update_keeps_old_project(self):
        original=self.live.state
        with closing(self.store.connect()) as db,db:
            db.execute("""CREATE TRIGGER full BEFORE UPDATE OF stamp ON projects WHEN NEW.seq=OLD.seq
                          BEGIN SELECT RAISE(ABORT,'full'); END""")
        with self.assertRaises(sqlite3.DatabaseError):
            self.store.open(self.live,self.second)
        self.check_original(original)

    def test_wrong_sequence_rejected_before_publication(self):
        original=self.live.state
        with closing(self.store.connect()) as db,db:
            db.execute('UPDATE projects SET seq=4 WHERE id=?',(self.second,))
        with self.assertRaisesRegex(ValueError,'sequence'):
            self.store.open(self.live,self.second)
        self.check_original(original)

    def test_another_writer_during_open(self):
        original=self.live.state
        def race(*_):
            with closing(self.store.connect()) as db,db:
                db.execute('UPDATE projects SET seq=2,ui=? WHERE id=?',(encode(snapshot(seq=2)),self.second))
        with self.assertRaisesRegex(ValueError,'concurrent'):
            self.store.open(self.live,self.second,prepare=race)
        self.check_original(original)

    def test_damaged_summary_can_only_be_copied(self):
        for bad in [b'bad',encode(dict(title='wrong',pos=6,verified=1)),
                    encode(dict(title='second',pos=6,verified=7))]:
            with closing(self.store.connect()) as db,db:
                db.execute('UPDATE projects SET summary=? WHERE id=?',(bad,self.second))
                old=db.execute('SELECT * FROM projects WHERE id=?',(self.second,)).fetchone()
            result=self.store.open(self.live,self.second)
            self.assertTrue(result['repair110'])
            self.assertEqual(result['ui']['verified'],1)
            number=result['data']['id']
            with self.assertRaises(ValueError):
                self.store.save(self.live,number,self.second,snapshot(seq=2))
            copy=self.store.save(self.live,number,'',snapshot(seq=2))
            self.assertNotEqual(self.second,copy)
            with closing(self.store.connect()) as db:
                self.assertEqual(old,db.execute('SELECT * FROM projects WHERE id=?',(self.second,)).fetchone())

    def test_bad_assets_rejected_in_preview_and_restore(self):
        file=Path(self.tmp.name)/'corrupt.flbackup'
        records=map(encode,[dict(title='live',pos=6,verified=1),snapshot(),{}])
        file.write_bytes(b'FLBACK01'+b''.join(len(b).to_bytes(4,'big')+b for b in records))
        for preview in (False,True):
            with self.assertRaises(ValueError):
                self.store.restore103(file,preview=preview)
        self.assertEqual(len(self.store.listing()),2)

    def test_oversized_kit_fails_before_update(self):
        self.live.state['kit']={'text':'x'*4_000_000}
        with self.assertRaisesRegex(ValueError,'large'):
            self.store.save(self.live,1,self.key,snapshot(seq=2))
        self.assertEqual(self.store.open(self.live,self.key)['ui']['seq'],1)


@unittest.skipUnless(os.name=='nt','uses Windows user protection')
class WindowsState110(unittest.TestCase):
    def test_encrypted_round_trip_isolated_folder(self):
        with tempfile.TemporaryDirectory() as root:
            path=Path(root)/'projects.db'
            store=Projects(path)
            title='私有工程110-XYZ'
            ui=snapshot(notes=['临时验证',None,'中文'],cart={'values':{},'sources':{}})
            key=store.save(host(title),1,'',ui)
            result=Projects(path).open(host('empty'),key)
            self.assertEqual(result['data']['title'],title)
            self.assertEqual(result['ui']['notes'],ui['notes'])
            self.assertEqual((result['ui']['verified'],result['ui']['pos']),(1,6))
            self.assertNotIn(title.encode(),path.read_bytes())
