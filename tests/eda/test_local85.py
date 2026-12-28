import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.eda import live, public_board as board


class LocalEditorTests(unittest.TestCase):
    def test_skip_incomplete_install(self):
        with tempfile.TemporaryDirectory() as root:
            old, new = Path(root)/'old', Path(root)/'new'
            for folder in (old, new):
                folder.mkdir()
                (folder/'lceda-pro.exe').touch()
            (new/'icudtl.dat').touch()
            with patch.object(os, 'get_exec_path', return_value=[str(old), str(new)]):
                self.assertEqual(live.editor_executable(), str(new/'lceda-pro.exe'))

    def check_match(self, count, title='demo', active=True):
        ref = 'a'*32
        target = dict(project='project', uuid=ref, title=title)
        tree = dict(project='project', title=title, items=[dict(name='main', uuid=ref)])
        with patch.object(live,'sessions',return_value=[dict(id=i) for i in range(count)]), \
             patch.object(live,'identify',return_value=target,side_effect=None if active else ValueError), \
             patch.object(live,'invoke',return_value=tree):
            return board.matching_editor('project', {ref}, 'demo')

    def test_one(self):
        self.assertEqual(self.check_match(1)[0], 0)

    def test_explain_without_guessing(self):
        for args, message in [((0,), '未检测到'), ((2,), '多份'), ((1,'demo_copy'), '工程名'), ((1,'demo',False), '活动 PCB')]:
            with self.subTest(args=args), self.assertRaisesRegex(board.EditorProblem,message):
                self.check_match(*args)

    def test_cli_error(self):
        with patch.object(live,'sessions',side_effect=ValueError), self.assertRaisesRegex(board.EditorProblem,'无法连接'):
            board.matching_editor('project', set(), 'demo')
