from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from zipfile import ZipFile
from src.ui.board_files import record,inventory,finish,save_blob,versions,inspect_zip
from src.agent_lab.reader import Library

def package(entries):
    f=BytesIO()
    with ZipFile(f,'w') as z:
        for n,data in entries.items():
            z.writestr(n,data)
    return f.getvalue()

class BoardTests(TestCase):
    def test_nested(self):
        inner=package({'pcb.GTL':'a','holes.TXT':'M48\n','note.TXT':'hello'})
        lib=Library()
        inventory(lib,{})
        lib.boms=[dict(name='bom_main.xlsx'),dict(name='BOM_disp.xlsx')]
        lib.gaps=[]
        record(lib,'Gerber.zip',package({'main.zip':inner,'disp.zip':inner}))
        finish(lib)
        self.assertEqual([x['tableName'] for x in lib.board_tasks],['bom_main.xlsx','BOM_disp.xlsx'])
        self.assertTrue(all(x['hold'] for x in lib.board_tasks))
        self.assertEqual(lib.packages['Z2'],inner)
        self.assertIn('钻孔',lib.board_tasks[0]['text'])
    def test_no_false_drill(self):
        self.assertEqual(inspect_zip('x.zip',package({'readme.txt':'Milling notes'})),[])
    def test_versions(self):
        self.assertEqual(versions('PCB ver1.2.zip'),['1.2'])
        self.assertEqual(versions('thermometer_v1.0.1.bin'),['1.0.1'])
        self.assertEqual(versions('3D打印1.3.zip'),['1.3'])
    def test_no_overwrite(self):
        with TemporaryDirectory() as tmp:
            f=Path(tmp)/'data.zip'
            save_blob(f,b'abc')
            with self.assertRaises(FileExistsError):
                save_blob(f,b'other')
            self.assertEqual(f.read_bytes(),b'abc')

    def test_revision_gate(self):
        lib=Library()
        inventory(lib,{})
        lib.boms=[dict(name='bom_main_v2.xlsx'),dict(name='bom_main_v1.xlsx')]
        lib.gaps=[]
        for rev in ('v1','v3'):
            record(lib,'main_'+rev+'.zip',package({'file.GTL':'a'}))
        finish(lib)
        self.assertEqual(lib.board_tasks[0]['tableName'],'bom_main_v1.xlsx')
        self.assertNotIn('tableName',lib.board_tasks[1])
