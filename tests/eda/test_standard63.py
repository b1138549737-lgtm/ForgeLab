import json
import unittest

from src.eda.standard63 import combine


class StandardEvidence(unittest.TestCase):
    def files(self, refs="R1", second="LED2", coord="100"):
        def part(ref):
            return ("LIB~0~0~package`LED`#@$TEXT~P~~~~~~~~~" + ref
                    + "#@$PAD~RECT~" + coord + "~20~2~3~2~N~1~0~~90")

        pcb = dict(head={"docType": "3"}, shape=[part("R1"), part(second)])
        csv = ("Name\tQuantity\tDesignator\tFootprint\tManufacturer Part\tSupplier Part\n"
               "Test\t1\t" + refs + "\t0603\tTest\tC1234\n")
        return [("board.json", json.dumps(pcb).encode()), ("bom.csv", csv.encode("utf16"))]

    def test_missing_is_not_an_assembly_decision(self):
        ev = combine(self.files())
        self.assertEqual(ev["view59"]["pads"]["R1"][0][1:4], [2, 100, -20])
        links = {r["ref"]: r for r in ev["links57"]}
        self.assertEqual(links["R1"]["side"], "底面")
        self.assertIn("表内未找到", links["LED2"]["issue"])
        self.assertFalse(links["R1"]["linked"])
        self.assertNotIn("view59", ev["text"])

    def test_invalid_pair(self):
        for files in (self.files("R9"), self.files(second="R1"), self.files(coord="NaN"), self.files()[:1]):
            with self.assertRaises(ValueError):
                combine(files)

    def test_board_and_table_identity(self):
        for model, conflict in [('ESP32-S3',True),('esp32c3',False),('',False)]:
            files=self.files()
            files[0]=('board.json',files[0][1].replace(b'package`LED`',b'package`LED`Manufacturer Part`ESP32-C3`',1))
            files[1]=('bom.csv',files[1][1].decode('utf16').replace('Test\tC1234',model+'\tC1234').encode('utf16'))
            ev=combine(files)
            g=ev['groups61'][0]
            self.assertEqual(bool(g.get('conflict102')),conflict)
            if conflict:
                self.assertFalse(g['valid'])
                self.assertIn('ESP32-C3',ev['text'])
                self.assertIn('ESP32-S3',g['reason101'])
            if not model:
                self.assertIn('未交叉核实',ev['text'])
