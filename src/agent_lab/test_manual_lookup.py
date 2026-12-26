import unittest
import json
from unittest.mock import patch
from .manual_lookup import locate,read,overview


class ManualLookupTests(unittest.TestCase):
    def test_reject_raw_path(self):
        for model in ['../evil','http://localhost/a.pdf','ESP32?key=abc','oc_sk_test']:
            self.assertIsNone(locate(model))

    def test_series_not_exact(self):
        entry=read('INA821IDGKR',lambda u:['INA821 instrumentation amplifier'])
        self.assertNotIn('snippets',entry)
        self.assertIn('系列',entry['status'])

    def test_longer_code_not_exact(self):
        self.assertNotIn('snippets',read('AO3401',lambda u:['AO3401A']) )

    def test_json_roundtrip(self):
        entry=read('INA821IDGKR',lambda u:['INA821','pin functions','INA821IDGKR'])
        self.assertEqual(entry,json.loads(json.dumps(entry)))
        self.assertEqual(entry['snippets'][0][0],3)

    def test_bad_download(self):
        def fail(url):raise TimeoutError()
        self.assertNotIn('snippets',read('BMP280',fail))

    @patch('src.agent_lab.vision.ask')
    def test_unverified_page(self,ask):
        ask.return_value=('{"items":[{"ref":"U1","text":"温度检测","page":99}]}','')
        data=dict(parts={'U1':'BMP280'},docs=[dict(refs=['U1'],snippets=[[1,'BMP280']])],paths=[],connectors=[])
        self.assertEqual(overview(data,'',None),[])
