import hashlib
from unittest import TestCase,skipUnless
from unittest.mock import patch
import struct
import os
from . import app_snapshot as app, esp_station as esp
from .serial_monitor import Monitor

class AppBackup(TestCase):
    def test_image_and_tail(self):
        v=bytearray(64)
        v[0]=233
        v[1]=1
        v[23]=1
        struct.pack_into('<I',v,28,16)
        v[32:36]=b'\x32\x54\xcd\xab'
        full=bytes(v)+hashlib.sha256(v).digest()
        self.assertEqual(app.app_image(full+bytes(4096)),full)
        for b in (full[:-2],bytes(100),full[:50]+b'x'+full[51:]):
            with self.assertRaises(ValueError):app.app_image(b)

    @skipUnless(os.name=='nt','DPAPI')
    def test_binding(self):
        d=(dict(chip='ESP32-S3',mb=16),'example')
        data=app.seal(d,b'layout',b'unit-test')
        self.assertEqual(app.unseal(d,b'layout',data),b'unit-test')
        for device,h,b in [((d[0],'other'),b'layout',data),(d,b'other',data),(d,b'layout',data[:-9])]:
            with self.assertRaises(ValueError):app.unseal(device,h,b)

    def test_bad_address(self):
        with patch.object(esp,'program') as write:
            with self.assertRaises(ValueError):
                app.commit(None,None,b'',[(0,'file',b'bad')],lambda *x:None)
            write.assert_not_called()

    def test_changed_layout(self):
        with patch.object(app,'layout',return_value=(b'b',4096)),patch.object(esp,'program') as write:
            with self.assertRaises(ValueError):
                app.commit(None,None,b'a',[(65536,'app',b'x')],lambda *x:None)
            write.assert_not_called()

    def test_cancel(self):
        s=esp.Station()
        s.device=({'port':'COM11','mb':16,'chip':'ESP32-S3'},'mock')
        s.pending='ticket',[(65536,'app',b'x')],['restore'],b'header'
        with patch.object(esp,'confirm',return_value=False),patch.object(app,'commit') as write:
            self.assertIn('取消',s.run('write','COM11','ticket')['message'])
            self.assertIsNone(s.pending)
            write.assert_not_called()

    def test_monitor_bound(self):
        m=Monitor()
        for i in range(400):m.lines.append(i)
        self.assertEqual(m.poll()['lines'][0],100)
        self.assertEqual(m.clear()['lines'],[])
        with esp.LOCK:
            self.assertIn('error',m.start('COM11',115200))
