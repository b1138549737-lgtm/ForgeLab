import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from src.ui import diagnostics107
from src.ui.project_space import Projects
from src.ui.session110 import WindowSession
from src.ui.workshop import Bridge


class WindowTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)

    def start(self):
        s=WindowSession(self.root)
        self.addCleanup(s.close)
        return s

    def test_two_live_windows_do_not_report_a_crash(self):
        a=self.start()
        b=self.start()
        self.assertIs(a.interrupted,False)
        self.assertIs(b.interrupted,False)
        a.close()
        b.close()
        self.assertIs(self.start().interrupted,False)

    def test_real_process_exit_higher_slot_and_clean_restart(self):
        a=self.start()
        script=('from src.ui.session110 import WindowSession;import sys,os;'
                's=WindowSession(sys.argv[1]);os._exit(23 if s.interrupted is False else 24)')
        result=subprocess.run([sys.executable,'-B','-c',script,str(self.root)],
                              cwd=Path(__file__).resolve().parents[2],timeout=20)
        self.assertEqual(result.returncode,23)
        a.close()
        restarted=self.start()
        self.assertIs(restarted.interrupted,True)
        self.assertIn('未正常关闭',diagnostics107.report(restarted.interrupted))
        other=self.start()
        self.assertIs(other.interrupted,False)
        other.close()
        restarted.close()
        final=self.start()
        self.assertIs(final.interrupted,False)
        final.close()
        for path in (self.root/'window-state-v1').iterdir():
            self.assertEqual(path.read_bytes(),b'FLW1-')

    def test_unreadable_markers_do_not_block_startup_or_change_files(self):
        p=self.root/'window-state-v1'
        p.write_bytes(b'unrelated')
        self.assertIsNone(self.start().interrupted)
        self.assertEqual(p.read_bytes(),b'unrelated')
        self.assertIn('检测不可用',diagnostics107.report(None))

    def test_ignores_unknown_bytes_and_records_only_finite_frame_time(self):
        p=self.root/'window-state-v1'/'w00.bin'
        p.parent.mkdir()
        p.write_bytes(b'private-string')
        self.assertIs(self.start().interrupted,False)
        self.assertEqual(p.read_bytes(),b'private-string')
        api=object.__new__(Bridge)
        diagnostics107.clear()
        self.addCleanup(diagnostics107.clear)
        for value in (True, -1, 600001, float('nan'), float('inf'), 'private-string'):
            self.assertFalse(api.first_frame110(value))
        self.assertTrue(api.first_frame110(37))
        self.assertFalse(api.first_frame110(12))
        self.assertIn('首页首次绘制估算：共 1 次',api.diagnostic_report107())
        self.assertNotIn('private-string',api.diagnostic_report107())
        self.assertNotIn('37.0 毫秒',api.diagnostic_clear107())


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.root=Path(tmp.name)
        self.addCleanup(tmp.cleanup)
        if os.name!='nt':
            guard=patch('src.ui.project_space.protect',lambda b,*_:b)
            guard.start()
            self.addCleanup(guard.stop)
        self.host=object.__new__(Bridge)
        self.host.state=dict(busy=False,id=7,title='临时存档 A',url='local',groups=[[],[],[],[],[]])
        self.db=self.host._projects=Projects(self.root/'local.db')
        self.key=self.save(1)
        self.assertFalse(self.db.listing()[0]['previous110'])
        self.save(2)
        self.assertTrue(self.db.listing()[0]['previous110'])
        self.addCleanup(diagnostics107.clear)

    def save(self,n):
        ui=dict(pos=n%7,verified=n%8,stage=0,seq=n,notes=[f'本地进度 {n}'],done=[])
        return self.db.save(self.host,7,getattr(self,'key',''),ui)

    def read(self,key):
        return Projects(self.db.path).open(NS(state={'busy':False,'id':0}),key)['ui']

    def test_previous_copy_keeps_live_key_and_only_one_revision(self):
        self.save(3)
        info=self.db.previous110(self.key,preview=True)
        self.assertEqual((info['seq'],info['done'],info['pos']),(2,2,2))
        with self.assertRaisesRegex(ValueError,'confirmation'):
            self.db.previous110(self.key)
        copy=self.db.previous110(self.key,expected=info['digest'])
        self.assertNotEqual(copy,self.key)
        self.assertEqual(self.db.current,(self.key,7))
        self.assertEqual(self.read(copy)['notes'],['本地进度 2'])
        self.assertEqual(self.read(self.key)['notes'],['本地进度 3'])
        self.assertFalse(next(i for i in self.db.listing() if i['key']==copy)['previous110'])
        with closing(self.db.connect()) as db:
            rows=list(db.execute('SELECT seq,successor,ui FROM previous110'))
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0][:2],(2,3))
            if os.name=='nt':self.assertNotIn('本地进度'.encode(),rows[0][2])

    def test_changed_since_preview_or_corrupt_never_inserts(self):
        old=self.db.previous110(self.key,preview=True)
        self.save(3)
        with self.assertRaisesRegex(ValueError,'changed revision'):
            self.db.previous110(self.key,expected=old['digest'])
        with closing(self.db.connect()) as db,db:
            db.execute('UPDATE previous110 SET seq=1')
        with self.assertRaisesRegex(ValueError,'sequence'):
            self.db.previous110(self.key,preview=True)
        self.assertEqual(len(self.db.listing()),1)

    def test_failed_save_rolls_back_revision_and_current(self):
        with closing(self.db.connect()) as db,db:
            db.execute("""CREATE TRIGGER block_update BEFORE UPDATE OF seq ON projects
                          BEGIN SELECT RAISE(ABORT,'storage error'); END""")
        with self.assertRaises(sqlite3.DatabaseError):
            self.save(3)
        self.assertEqual(self.db.previous110(self.key,preview=True)['seq'],1)
        self.assertEqual(self.read(self.key)['seq'],2)
        self.assertEqual(self.db.last_seq,2)

    def test_process_ends_mid_transaction_without_publishing_partial_progress(self):
        # Install a hook only on the disposable connection. Stop after the previous
        # revision has been written, as SQLite starts modifying the current one.
        script="""
import os, sys, sqlite3
from types import SimpleNamespace as NS
from pathlib import Path
from src.ui import project_space as ps
if os.name!='nt':
    ps.protect=lambda b,*_:b
class Interrupted(ps.Projects):
    def connect(self):
        db=super().connect()
        db.create_function('interrupt110',0,lambda:os._exit(23))
        db.execute("CREATE TEMP TRIGGER stop110 BEFORE UPDATE OF seq ON projects BEGIN SELECT interrupt110(); END")
        return db
store=Interrupted(Path(sys.argv[1]))
host=NS(state=dict(id=1,busy=False))
ui=store.open(host,sys.argv[2])['ui']
store.save(host,host.state['id'],sys.argv[2],dict(ui,seq=3,notes=['uncommitted']))
"""
        proc=subprocess.run([sys.executable,'-B','-c',script,str(self.db.path),self.key],
                            cwd=Path(__file__).resolve().parents[2],timeout=30)
        self.assertEqual(proc.returncode,23)
        self.assertEqual(self.read(self.key)['seq'],2)
        self.assertEqual(self.db.previous110(self.key,preview=True)['seq'],1)
        with closing(self.db.connect()) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchall(),[('ok',)])

    def test_corrupt_current_progress_does_not_destroy_previous(self):
        with closing(self.db.connect()) as db,db:
            db.execute("UPDATE projects SET ui=X'01',summary=X'02'")
        self.assertTrue(self.db.listing()[0]['previous110'])
        info=self.db.previous110(self.key,preview=True)
        copy=self.db.previous110(self.key,expected=info['digest'])
        self.assertEqual(self.read(copy)['seq'],1)
        self.assertEqual(len(self.db.listing()),2)

    def test_native_confirmation_cancel_change_and_success(self):
        self.host._main=NS(create_confirmation_dialog=lambda *_:False)
        self.assertIn('已取消',self.host.recover110(self.key))
        self.assertEqual(len(self.db.listing()),1)
        def confirm(*_):
            self.save(3)
            return True
        self.host._main.create_confirmation_dialog=confirm
        self.assertIn('已更新',self.host.recover110(self.key))
        self.assertEqual(len(self.db.listing()),1)
        self.host._main.create_confirmation_dialog=lambda *_:True
        self.assertIn('已恢复',self.host.recover110(self.key))
        self.assertEqual(len(self.db.listing()),2)

    def test_export_preserves_existing_file_and_leaves_no_partial(self):
        p=self.root/'a.flbackup'
        with patch('src.ui.project_space.os.fsync',side_effect=OSError('disk full')),self.assertRaises(OSError):
            self.db.backup103(self.key,p)
        self.assertFalse(p.exists())
        self.assertFalse(list(self.root.glob('.flbackup-*')))
        self.db.backup103(self.key,p)
        original=p.read_bytes()
        self.save(3)
        with self.assertRaises(FileExistsError):
            self.db.backup103(self.key,p)
        self.assertEqual(p.read_bytes(),original)
        backup=self.db.restore103(p,preview=True)
        self.assertEqual(backup['seq'],2)
        copy=self.db.restore103(p,expected=backup['digest'])
        self.assertEqual(self.read(copy)['seq'],2)
        self.assertEqual(self.read(self.key)['seq'],3)

    def test_backup_swap_or_trailing_data_never_inserted(self):
        a,b=self.root/'a.flbackup',self.root/'b.flbackup'
        self.db.backup103(self.key,a)
        preview=self.db.restore103(a,preview=True)
        self.save(3)
        self.db.backup103(self.key,b)
        with self.assertRaisesRegex(ValueError,'changed backup'):
            self.db.restore103(b,expected=preview['digest'])
        a.write_bytes(a.read_bytes()+b'garbage')
        with self.assertRaisesRegex(ValueError,'extra data'):
            self.db.restore103(a,preview=True)
        self.assertEqual(len(self.db.listing()),1)

    def test_old_schema_adds_revision_on_first_update(self):
        path=self.root/'legacy.db'
        with closing(self.db.connect()) as db:
            row=db.execute('SELECT * FROM projects').fetchone()
        with closing(sqlite3.connect(path)) as db,db:
            db.execute('CREATE TABLE projects (id TEXT PRIMARY KEY,stamp INTEGER,seq INTEGER,summary BLOB,ui BLOB,assets BLOB)')
            db.execute('INSERT INTO projects VALUES(?,?,?,?,?,?)',row)
        store=Projects(path)
        self.assertFalse(store.listing()[0]['previous110'])
        host=NS(state=dict(id=0,busy=False))
        ui=store.open(host,self.key)['ui']
        store.save(host,host.state['id'],self.key,dict(ui,seq=3))
        self.assertEqual(store.previous110(self.key,preview=True)['seq'],2)
        with closing(store.connect()) as db:
            self.assertEqual(db.execute('PRAGMA integrity_check').fetchone()[0],'ok')
