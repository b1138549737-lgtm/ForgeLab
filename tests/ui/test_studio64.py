import tempfile
import unittest
from pathlib import Path

from src.ui.project_space import Projects


class Workspace64(unittest.TestCase):
    def test_preferences_survive_reopen_without_changing_projects(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'workspace.db'
            db = Projects(path)
            key = 'star:' + 'a' * 32
            self.assertFalse(db.preference64('fold'))
            self.assertTrue(db.preference64('fold', True))
            self.assertTrue(db.preference64(key, True))
            new = Projects(path)
            self.assertTrue(new.preference64(key))
            self.assertTrue(new.preference64('fold'))
            self.assertFalse(new.preference64(key, False))
            self.assertEqual(new.listing(), [])

    def test_preference_keys_are_scoped(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Projects(Path(tmp) / 'workspace.db')
            for key in ('', 'title', 'star:wrong', 'fold:1', 'star:' + 'a' * 33):
                with self.assertRaises(ValueError):
                    db.preference64(key, True)

    def test_offline_assets(self):
        path = Path(__file__).resolve().parents[2] / 'src' / 'ui'
        for name in ('home64', 'guide64'):
            text = (path / (name + '.html')).read_text('utf8')
            self.assertNotIn('<script src=', text)
            self.assertIn('/*WA_JS*/', text)
            self.assertIn('/*WA_THEME*/', text)
            self.assertIn('host.loaded(window', text)
        for name in ('components64.js', 'components64.css', 'components64.NOTICE'):
            self.assertGreater((path / name).stat().st_size, 1024)
