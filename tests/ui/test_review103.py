"""Run offline against the public sample and temporary snapshots only."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

from src.ui.project_space import Projects
from src.ui.workshop import Bridge


class Review103(unittest.TestCase):
    def test_practice_uses_checker(self):
        wrong = Bridge.practice103(None, 'A')
        self.assertEqual(wrong['file'], 'MATCH')
        self.assertEqual(wrong['status'], 'SIGNAL_CONFLICT')
        self.assertEqual(Bridge.practice103(None, 'B')['status'], 'SCOPED_MATCH')

    def test_backup_creates_a_new_project(self):
        with tempfile.TemporaryDirectory() as root, patch('src.ui.project_space.protect', lambda b,*_:b):
            project = Projects(Path(root)/'test.db')
            file = Path(root)/'local.flbackup'
            host = NS(state=dict(busy=False,id=1,title='A',url='local',groups=[['one']]))
            ui = dict(pos=3,verified=3,notes=['progress'],done=[],stage=1,seq=1,cart=dict(photos103=True))
            key = project.save(host,1,'',ui)
            project.backup103(key,file)
            with self.assertRaises(FileExistsError):
                project.backup103(key,file)
            copy = project.restore103(file)
            self.assertNotEqual(copy,key)
            for k in (key,copy):
                restored = project.open(host,k)['ui']
                self.assertEqual(restored['notes'],ui['notes'])
                self.assertTrue(restored['cart']['photos103'])
            file.write_bytes(file.read_bytes()[:-1])
            with self.assertRaises(ValueError):
                project.restore103(file)
            self.assertEqual(len(project.listing()),2)
