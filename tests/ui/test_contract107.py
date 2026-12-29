import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from contextlib import closing
from src.ui.project_space import Projects, encode, validate_summary107


class Contract107(unittest.TestCase):
    def test_preview_is_not_confirmation(self):
        validate_summary107(dict(title='preview',pos=6,verified=0))
        for value in (True, 8, -1, '3', None):
            with self.assertRaises(ValueError):
                validate_summary107(dict(title='test',pos=0,verified=value))

    @patch('src.ui.project_space.protect',lambda b,*_:b)
    def test_bad_summary_isolated(self):
        with tempfile.TemporaryDirectory() as root:
            store=Projects(Path(root)/'work.db')
            with closing(store.connect()) as db,db:
                for key,title in [('a','normal'),('b',[])]:
                    db.execute('INSERT INTO projects VALUES(?,?,?,?,?,?)',
                               (key,1,1,encode(dict(title=title,pos=1,verified=0)),None,None))
            rows={r['key']:r for r in store.listing()}
            self.assertTrue(rows['b']['unreadable'])
            self.assertEqual(rows['a']['title'],'normal')

    @patch('src.ui.project_space.protect',lambda b,*_:b)
    def test_inconsistent_backup_never_inserted(self):
        with tempfile.TemporaryDirectory() as root:
            store=Projects(Path(root)/'work.db')
            file=Path(root)/'local.flbackup'
            records=map(encode,[dict(title='test',pos=6,verified=7),
                dict(pos=6,verified=0,stage=0,notes=[],done=[],seq=1),{}])
            file.write_bytes(b'FLBACK01'+b''.join(len(b).to_bytes(4,'big')+b for b in records))
            for preview in (True,False):
                with self.assertRaisesRegex(ValueError,'inconsistent progress'):
                    store.restore103(file,preview=preview)
            self.assertEqual(store.listing(),[])
