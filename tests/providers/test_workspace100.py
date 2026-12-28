import unittest
from types import SimpleNamespace
from unittest.mock import patch

from src.providers.workspace100 import describe, lookup


class WorkspaceTests(unittest.TestCase):
    def info(self, question='下一步'):
        return {'问题': question, '现场进度':{'当前板':'main','PCB可定位位号数':5},
                '核对位号':'J1','位号资料':[{'板名':'main'}],'资料条数':{'source':0}}

    def test_only_local_targets(self):
        s = self.info()
        describe(s, 3, ['pin','stock','board','send','order','program'])
        self.assertEqual(set(s['工作区']), {'pin','stock'})
        self.assertEqual(s['定位目标'], {'ref':'J1','board':'main'})

    def test_no_navigation_or_network(self):
        s = self.info('只回答，不要联网')
        describe(s, 5, ['program'])
        self.assertFalse(s['工作区'])
        self.assertNotIn('公开补查', s)

    def test_no_fabricated_target(self):
        s = self.info()
        s['现场进度']['PCB可定位位号数'] = 0
        describe(s, 4, ['pin'])
        self.assertFalse(s['工作区'])

    def test_public_result_excludes_contents(self):
        url = 'https://image.lceda.cn/attachments/example.cpp'
        with patch('src.agent_lab.resources.get',return_value=b'void setup() { Serial.begin(9600); }') as get:
            result = lookup(SimpleNamespace(downloads84=[('code.cpp',url)]), None)
        get.assert_called_once_with(url, 8*1024*1024)
        self.assertGreater(result['源码线索数'], 0)
        self.assertNotIn('Serial',str(result))
        self.assertNotIn('code.cpp',str(result))

    def test_no_foreign_download(self):
        with patch('src.agent_lab.resources.get') as get:
            lookup(SimpleNamespace(downloads84=[('code.cpp','https://example.org/code.cpp')]), None)
        get.assert_not_called()
