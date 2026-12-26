from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
from .selection import enrich, crosscheck, candidate, signals
import io
import zipfile


class SelectionTests(TestCase):
    def test_passive(self):
        part=dict(model='4.7K',pkg='R0805')
        self.assertEqual(candidate(part)[0],'C17673')
        self.assertIsNone(candidate(dict(part,pkg='R0402')))

    def test_conflict(self):
        r=dict(model='CC0603KRX7R5BB104',spec='100nF',pkg='C0805',code='C5445386',parts=['B01 C1'],qty=1)
        with patch('src.agent_lab.products.cards',side_effect=[[dict(code='C5445386',package='0603')],[{}]]):
            enrich(dict(lines=[r],materials=[]),SimpleNamespace(),{})
        self.assertTrue(r['selection']['blocked'])
        self.assertNotIn('url',r['selection'])

    def test_net_guard(self):
        lib=SimpleNamespace(purchase_nets={'B01':{'K1':{'1':'+5V','2':'+5V','3':'A','4':'B'},'P1':{'1':'A','2':'GND'},'土壤湿度':{'1':'+5V'}}})
        rows=[dict(item=n,selection=dict(url='test',notes=[])) for n in ['水泵','土壤湿度传感器']]
        crosscheck(dict(materials=rows),lib)
        for row in rows:
            self.assertTrue(row['selection']['hold'])
            self.assertNotIn('url',row['selection'])

    def test_header_alone_not_enough(self):
        archive=io.BytesIO()
        with zipfile.ZipFile(archive,'w') as z:
            z.writestr('main.c','//BH1750_Init();bh_data_read();')
            z.writestr('BH1750.h','BH1750_GPIO_PORT GPIOB BH1750_SCL_PIN GPIO_Pin_10 BH1750_SDA_PIN GPIO_Pin_11')
            z.writestr('BH1750.c','bh_data_read(void)')
        self.assertFalse(signals(SimpleNamespace(purchase_nets={'A':{}},fw_blobs={'a':archive.getvalue()}))[1])
