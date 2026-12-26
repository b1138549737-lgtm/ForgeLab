from unittest import TestCase
from src.eda.fit import evaluate,pins,standard
import json


class FitTest(TestCase):
    def test_pin_collision(self):
        raw='PROTEL NETLIST 2.0\n(\nGND\nU2-2 x\n)\n'
        self.assertEqual(pins(raw),{'U2':{'2':'GND'}})
        with self.assertRaises(ValueError):pins(raw+'(\nDATA\nU2-2 x\n)\n')
        with self.assertRaises(ValueError):pins(raw[:-2])

    def test_grid(self):
        pads=[[str(i),12,10*(i%2),10*(i//2),'RECT',6,6,0,['ROUND',40.158]] for i in range(16)]
        pt=dict(ref='U2',pads=pads,netNames={'1':'GND'})
        row=evaluate(pt,'C54973830',{'U2':{'1':'GND'}})
        self.assertIn('阵列与孔径相符',row['geometry'])
        pads[4][2]+=1
        row=evaluate(pt,'C54973830',{'U2':{'1':'VCC'}})
        self.assertNotIn('相符',row['geometry'])
        self.assertIn('不同',row['checks'][0])

    def test_keyboard_net(self):
        from src.eda.fit import local_net
        net=b'[\nUSBTYPE-C1\n]\n(\nCC1\nUSBTYPE-C1-A5\n)\n'
        self.assertEqual(local_net(net,['USBTYPE-C1']),{'USBTYPE-C1':{'A5':'CC1'}})
        with self.assertRaises(ValueError):local_net(net,['UNKNOWN'])

    def test_standard_reject(self):
        with self.assertRaises(ValueError):
            standard(json.dumps({'head':{'docType':'1'},'shape':[]}).encode())
