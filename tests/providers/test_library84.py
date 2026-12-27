import io
import unittest
import zipfile
from types import SimpleNamespace

from src.providers.library84 import circuit, public_index, scan, tree, MISSING, KINDS
from src.providers.planner83 import BranchPlan, validate


class LibraryTests(unittest.TestCase):
    def pack(self, member='src/main.cpp'):
        data=io.BytesIO()
        with zipfile.ZipFile(data,'w') as z:
            z.writestr(member,'void setup() {\n pinMode(LED_PIN, OUTPUT);\n // GPIOA\n const char *password="SDA";\n}')
        return data.getvalue()

    def test_archive(self):
        out=scan('demo.zip',self.pack())
        self.assertIn('main.cpp L2 · pinMode, LED_PIN',out['source'])
        self.assertNotIn('SDA',str(out))
        self.assertNotIn('GPIOA',str(out))
        with self.assertRaises(ValueError):
            scan('demo.zip',self.pack('../main.cpp'))

    def test_links(self):
        urls=[]
        def fetch(url,size):
            urls.append(url)
            return self.pack()
        page=SimpleNamespace(downloads84=[('one.zip','https://example.org/x.zip'),
                                         ('two.zip','https://image.lceda.cn/attachments/a.zip')])
        self.assertTrue(public_index(page,fetch)['source'])
        self.assertEqual(urls,['https://image.lceda.cn/attachments/a.zip'])

    def test_endpoint(self):
        parts={'U1':dict(sch={'model':'TEST1','ref':'U1','nets':{'1':'A','2':'B'}},
                         pins={'1':'A','2':'C'})}
        def read():
            return circuit({'boards':[dict(pcb='A',parts=parts)]})[0]['rows'][0]
        self.assertIn('1=A',read())
        self.assertNotIn('2=B',read())
        parts['U1']['sch']['nets']={}
        self.assertIn('仅 PCB',read())

    def test_feedback(self):
        rows={k:[v] for k,v in zip(KINDS,MISSING)}
        rows['schematic']=['A · U1 TEST1 · 同名端点 2','B · FPC1 TEST2 · 同名端点 3']
        state={'资料工具':rows,'必查':['schematic'],'首步可选':['assembly'],
               '关联范围':{'assembly':['bom']},'查询范围':{'assembly':{}},
               '工程分支':[{'板名':'A','用户记录':['已焊接']},{'板名':'B','用户记录':[]}]}
        plan=BranchPlan(area='assembly',then='bom',focus='collect',cite='',branch='B',evidence='schematic2')
        reads={'bom','assembly','schematic'}
        self.assertIsNone(validate(plan,state,reads))
        self.assertTrue(validate(plan,state,reads-{'schematic'}))
        self.assertTrue(validate(plan.model_copy(update={'evidence':'schematic1'}),state,reads))
        self.assertTrue(validate(plan.model_copy(update={'evidence':'schematic1','branch':'A'}),state,reads))
        self.assertIn('FPC1',tree(state)[1]['checks'][0])
