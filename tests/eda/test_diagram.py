import copy
import json
from pathlib import Path
import unittest
import os
from src.eda.diagram import analyze, parse_nets

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / 'examples' / 'eda'


class DiagramTests(unittest.TestCase):
    def setUp(self):
        self.m = json.loads((DEMO / 'interface.json').read_text())
        self.cap = json.loads((DEMO / 'simulated/A.capture.json').read_text())
        self.a = (DEMO / 'simulated/A.net').read_bytes()
        self.b = (DEMO / 'simulated/B.net').read_bytes()

    def rows(self, data=None):
        return analyze(self.a if data is None else data, self.cap, self.m)['signals']

    def test_ab_and_provenance(self):
        self.assertEqual([r['gpio'] for r in self.rows()], [8,9])
        self.assertEqual([r['gpio'] for r in self.rows(self.b)], [10,9])
        self.assertEqual([r['mcu']['pad'] for r in self.rows(self.b)], ['18','17'])
        self.assertEqual(analyze(self.a,self.cap,self.m)['evidence_kind'],'simulated')

    def test_wrong_sheet(self):
        self.cap['sheet_id']='Other'
        self.assertEqual({r['reason'] for r in self.rows()}, {'WRONG_OR_UNKNOWN_SHEET'})

    def test_export_empty_or_truncated(self):
        for text in [b'', b'(\nN\nU1-12\n']:
            self.assertTrue(all(r['gpio'] is None for r in self.rows(text)))

    def test_unsupported_syntax(self):
        with self.assertRaises(ValueError): parse_nets('(\nN\nU1.12\n)')

    def test_ambiguous(self):
        rows=self.rows(self.a.replace(b'U1-12',b'U1-12\nU1-18'))
        self.assertEqual(rows[0]['state'],'ambiguous')
        self.assertIsNone(rows[0]['gpio'])
        self.assertEqual(rows[1]['gpio'],9)

    def test_missing_datasheet(self):
        self.m.pop('url')
        self.assertEqual(self.rows()[0]['reason'], 'MISSING_PIN_TABLE')

    def test_same_path_changed_contents_invalidate_id(self):
        a=analyze(self.a,self.cap,self.m)
        b=analyze(self.b,self.cap,self.m)
        self.assertNotEqual(a['record_id'],b['record_id'])
        m=copy.deepcopy(self.m);m['source']+=' revised'
        self.assertNotEqual(a['record_id'],analyze(self.a,self.cap,m)['record_id'])

    def test_declared_real_without_capture_evidence(self):
        self.cap['evidence_kind']='real'
        self.assertTrue(all(r['gpio'] is None for r in self.rows()))
        self.assertNotEqual(analyze(self.a,self.cap,self.m)['evidence_kind'],'real')

    def test_incomplete_sync(self):
        self.cap['sync_ok']=False
        self.assertEqual(self.rows()[0]['reason'],'SCHEMATIC_NOT_READY')

    def test_wrong_part(self):
        self.assertEqual(self.rows(self.a.replace(b"ESP32-S3-WROOM-1", b"OtherModule"))[0]["reason"],"MODULE_IDENTITY_NOT_CONFIRMED")

    def test_sda_scl_shorted(self):
        self.assertTrue(all(r['gpio'] is None for r in self.rows(b'(\nBUS\nJ1-3\nJ1-4\nU1-12\n)')))

    def test_pin_on_multiple_nets(self):
        self.assertIsNone(self.rows(self.a+b'\n(\nOTHER\nU1-12\n)')[0]['gpio'])

    def test_duplicate_or_corrupt_blocks(self):
        for blob in ['(\nN\nU1-12\nU1-12\n)', '(\nN\nU1-12\n)\n(\nN\nJ1-3\n)', '[\nU1\n)']:
            with self.assertRaises(ValueError): parse_nets(blob)

    @unittest.skipIf(not (DEMO/'native').exists() and os.getenv("FORGELAB_STRICT_FIXTURES")!="1", "需要未分发的原始 EDA 或固件证据")
    def test_real_native_file_shape_only(self):
        for rev in 'AB':
            folder=DEMO/'native'/('ForgeLab-'+rev)
            idx=json.loads(next(folder.glob('*.eprj3')).read_text(encoding='utf-8'))
            source=(folder/'sch/Display/Bus.esch2').read_text(encoding='utf-8')
            records=[tuple(map(json.loads,line[:-1].split('||',1))) for line in source.splitlines()]
            page=next(b for h,b in records if h['type']=='DOCHEAD' and b['docType']=='SCH_PAGE')
            self.assertIn(page['uuid'],idx['profile']['sheets'])
            self.assertEqual(sum(h['type']=='WIRE' for h,b in records),2)
            self.assertEqual(sum(h['type']=='COMPONENT' for h,b in records),2)
