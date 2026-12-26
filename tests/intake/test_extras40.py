import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from src.agent_lab.kit40 import extras40


class AuthorNotes(unittest.TestCase):
    def test_notes_keep_group_and_do_not_invent_quantity(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'parts.xlsx'
            book = Workbook()
            book.active.title = '工具'
            book.active.append(['名称', '规格', '备注', '链接'])
            book.active.append(['烧录器', None, '可选 AT-Link', 'unrelated'])
            sheet = book.create_sheet('辅料')
            sheet.append(['规格', '名称'])
            sheet.append(['M2*6', '螺钉'])
            book.save(path)
            book.close()
            self.assertEqual(extras40(path), [
                ['工具', '烧录器', '规格未填写', '数量待核', '可选 AT-Link'],
                ['辅料', '螺钉', 'M2*6', '数量待核', ''],
            ])
