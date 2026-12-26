from unittest import TestCase
from unittest.mock import patch
import struct
import hashlib
from . import esp_station as esp

DEVICE=dict(port='COM11',chip='ESP32-S3',mb=16,revision='0.2')
FILES=[(0,'boot.bin',b'boot'),(32768,'partition.bin',b'table'),(65536,'app.bin',b'application')]

class StationTests(TestCase):
    def test_detect(self):
        text='esptool v5.2.0\nChip type: ESP32-S3 (QFN56) (revision v0.2)\nMAC: 00:00:00:00:00:00\nEmbedded PSRAM 8MB\nDetected flash size: 16MB'
        d,identity=esp.parse_device(text,'COM11')
        self.assertEqual((d['mb'],d['chip'],d['psram']),(16,'ESP32-S3','8MB'))
        self.assertNotIn(identity,str(d))
        with self.assertRaises(ValueError):esp.parse_device(text.replace('16MB','unknown'),'COM11')

    def test_wrong_chip(self):
        with self.assertRaisesRegex(ValueError,'ESP32-C3'):
            esp.image(None,b'\xe9'+bytes(11)+b'\x05'+bytes(50),DEVICE)

    def test_capacity_bounds(self):
        def partition(offset,size):
            entries=struct.pack('<HBBII16sI',0x50aa,0,0,offset,size,b'factory',0)
            return entries+b'\xeb\xeb'+b'\xff'*14+hashlib.md5(entries,usedforsecurity=False).digest()+b'\xff'*(3072-64)
        p=partition(65536,1048576)
        esp.table(p,16<<20,144384)
        for data,size in [(p,1048577),(partition(32768,1048576),144384),(partition(65536,16<<20),144384),(b'x'+p[1:],144384)]:
            with self.assertRaises(ValueError):esp.table(data,16<<20,size)

    def test_wrong_ticket(self):
        st=esp.Station()
        st.device=(DEVICE,'unit-a')
        st.pending='nonce',FILES,[]
        with patch.object(esp,'confirm') as c:
            self.assertIn('error',st.run('write','COM11','invalid'))
            c.assert_not_called()

    def test_decision_and_swap(self):
        for approved,same in [(False,True),(True,False),(True,True)]:
            st=esp.Station()
            st.device=(DEVICE,'unit-a')
            st.exe='dummy'
            st.pending='nonce',FILES,['example']
            with patch.object(esp,'confirm',return_value=approved),patch.object(esp,'detect',return_value=(DEVICE,'unit-a' if same else 'unit-b')),patch.object(esp,'program') as p:
                out=st.run('write','COM11','nonce')
                self.assertEqual(p.called,approved and same)
                self.assertEqual(bool(out.get('done')),approved and same)
                self.assertIn('error',st.run('write','COM11','nonce'))
                self.assertIsNone(st.pending)

    def test_cli_dry(self):
        with patch.object(esp,'call') as call:
            esp.program('mock',DEVICE,FILES)
            args=call.call_args.args[1]
            self.assertEqual(args[-6:],['0x0','part0.bin','0x8000','part1.bin','0x10000','part2.bin'])
            self.assertNotIn('--force',args)
            self.assertNotIn('erase-flash',args)
