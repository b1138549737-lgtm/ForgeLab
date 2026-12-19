"""These tests do not execute EDA, open a session, or validate an actual exported netlist."""
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path
from src.eda.capture import safe_local, select_session
from src.eda.diagram import analyze

class CaptureBoundaries(unittest.TestCase):
    def test_evidence_reparse_point_rejected(self):
        root=Path(__file__).resolve().parents[2]
        redirect=root/'examples'/'eda'/'evidence'
        def lstat(path):
            return SimpleNamespace(st_mode=0,st_file_attributes=0x400 if path==redirect else 0)
        with patch.object(type(root),'lstat',lstat):
            with self.assertRaisesRegex(ValueError,'Reparse'):
                safe_local(redirect/'a'/'export.net',root,allow_missing=True)

    def test_evidence_cannot_escape_root(self):
        root=Path(__file__).resolve().parents[2]
        with self.assertRaises(ValueError):
            safe_local(root.parent/'outside'/'export.net',root,allow_missing=True)

    def test_no_public_evidence_promotion_flag(self):
        with self.assertRaises(TypeError):
            analyze(b'',{}, {},export_verified=True)

    def test_closed_or_wrong_project_is_rejected(self):
        p=Path('ForgeLab-A.eprj3').resolve()
        for state,path in [('closed',str(p)),('active',str(p.with_name('different.eprj3'))),('unknown',str(p))]:
            with self.assertRaises(ValueError):
                select_session([dict(status=state,path=path,sessionId='s')],p,'s')

    def test_one_exact_active_session_required(self):
        p=Path('ForgeLab-A.eprj3').resolve()
        row=dict(status='alive',path=str(p),sessionId='s')
        self.assertEqual(select_session([row],p,'s'),row)
        with self.assertRaises(ValueError):
            select_session([row,row],p,'s')

    def test_pathless_gui_requires_verified_identity(self):
        p=Path('ForgeLab-B.eprj3').resolve()
        row=dict(status='alive',path=None,sessionId='s',origin='user',title='ForgeLab-B | editor')
        with self.assertRaises(ValueError):
            select_session([row],p,'s')
        self.assertEqual(select_session([row],p,'s','a'*64),row)
        for changes in (dict(title='Other | editor'),dict(origin='cli'),dict(path=str(p.with_name('other.eprj3')))):
            with self.assertRaises(ValueError):
                select_session([{**row,**changes}],p,'s','a'*64)
