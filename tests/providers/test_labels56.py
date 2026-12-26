import unittest
from src.providers.labels56 import labels

class Labels(unittest.TestCase):
    def test_roles_and_dedup(self):
        d='原页设计入口 · 时钟1.2 在编辑器中打开（尚未下载工程）\n待分类 · 烧录工具包_V1.1.5.zip · 仅文件名\n结构 · case.stl · 仅文件名\n'
        items=labels('时钟V1.3.0最终版',dict(publicSections={'D2':d+d,'P1':'不属于设计入口'}))
        self.assertEqual([(r['kind'],r['version']) for r in items],[('标题','1.3.0'),('设计入口','1.2'),('工具','1.1.5'),('结构件','')])
    def test_unknown(self):
        self.assertEqual(labels('未知',{})[0]['version'],'')
    def test_ignore_unrelated(self):
        self.assertEqual(len(labels('标题',dict(publicSections={'P1':'待分类 · aa.bin · 仅文件名'}))),1)
