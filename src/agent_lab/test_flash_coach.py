from unittest import TestCase
from unittest.mock import patch
from threading import Event
from .flash_coach import delta,local,review

class FlashCoach(TestCase):
    def test_port(self):
        before={'COM3':'蓝牙','COM4':'蓝牙'}
        self.assertEqual(delta(before,dict(before,COM7='USB 串口'))['hint'],'COM7')
        self.assertIsNone(delta(before,dict(before,COM7='蓝牙'))['hint'])
        self.assertIsNone(delta(before,dict(before,COM7='串口',COM8='串口'))['hint'])
        self.assertEqual(delta(before,{})['removed'],['COM3','COM4'])

    def test_diagnostic(self):
        samples={'设备描述符请求失败':'usb','PermissionError: Access is denied':'busy',
            'Failed to connect to ESP32-C3: Wrong boot mode detected':'mode',
            'Failed to connect to ESP32-C3: No serial data received':'silent',
            'This chip is ESP32-S3 not ESP32-C3':'chip',
            'Invalid head of packet':'packet',
            'MD5 of file does not match data in flash':'verify',
            'fatal error: foo.h: No such file or directory':'build',
            'FileNotFoundError':'missing','overlap':'layout','error':'unknown'}
        for text,k in samples.items():self.assertEqual(local(text)['kind'],k,text)

    @patch('src.agent_lab.vision.ask')
    def test_filtered(self,ask):
        ask.return_value=('{"kind":"busy","next":"missing"}','deepseek-v4.1-flash')
        label=local('PermissionError: Access is denied, COM1234 example_privacy_marker')['kind']
        out=review('dummy',label,{'entries':[dict(name='example_privacy_marker',chip='ESP32-C3')]},2,Event())
        self.assertIn('端口',out)
        self.assertNotIn('example_privacy_marker',str(ask.call_args))
        self.assertNotIn('COM1234',str(ask.call_args))
        self.assertIn('不一致',review('dummy','layout',{},0,Event()))

    @patch('src.agent_lab.vision.ask')
    def test_snapshot(self,ask):
        ask.return_value=('{"kind":"packet","next":"mode","raw":"untrusted content"}','deepseek-v4.1-flash')
        out=review('dummy','unknown',{},1,Event(),'example')
        self.assertNotIn('untrusted',out)
        self.assertEqual(ask.call_args.args[3],{'I1':'example'})
        self.assertIn('证据不足',review('dummy','unknown',{},2,Event()))
