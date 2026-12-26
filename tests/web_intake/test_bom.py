from io import BytesIO
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

from src.intake.bom_file import decode_file, append_linked_tables
from src.web_intake.bom import paired, table_rows, export_csv, inline_rows, sources


class ProcurementTests(TestCase):
    def test_decimal(self):
        data = sources("",[[["名称","数量"],["ABC123-3.3","1"],["ABC123-5.0","2"]]])
        self.assertEqual([r["model"] for r in paired(data[0]["rows"])],["ABC123-3.3","ABC123-5.0"])

    def test_not_parts(self):
        for line in ("T1 2个","MP3 18条提示音","ESP32有5个管脚"):
            self.assertFalse(paired(inline_rows(line)))

    def test_count(self):
        rows=table_rows([["型号","位号","数量"],["ABC123","U1-U4",""],["ABC234","U5","3"]],"模拟")
        self.assertEqual([r["qty"] for r in paired(rows)],[4])

    def test_repeat(self):
        self.assertFalse(paired(table_rows([["型号","位号"],["ABC123","U1"],["ABC234","U1"]],"模拟")))

    def test_export(self):
        row=table_rows([["型号","数量","备注"],["ABC123",2,"DNP"]],"模拟")[0]
        self.assertFalse(paired([row]))
        row["name"]="=1+1"
        self.assertIn("'=1+1",export_csv([row]))

    def test_zip(self):
        for name in ("../bom.csv","bom.csv"):
            mem=BytesIO()
            with ZipFile(mem,"w") as z:
                z.writestr(name,"型号,数量\nABC123,2")
            if name.startswith("."):
                with self.assertRaises(ValueError):
                    decode_file("a.zip",mem.getvalue())
            else:
                self.assertEqual(decode_file("a.zip",mem.getvalue())[0]["rows"][0]["qty"],2)

    def test_xlsx(self):
        from openpyxl import Workbook
        book=Workbook()
        book.active.append(["型号","数量"])
        book.active.append(["ABC123","=1+1"])
        book.active.append(["ABC234",2])
        buf=BytesIO()
        book.save(buf)
        self.assertEqual([r["model"] for r in paired(decode_file("a.xlsx",buf.getvalue())[0]["rows"])],["ABC234"])

    @patch("src.web_intake.public_page.public_bom_bytes",return_value=b"Model,Qty\nABC123,2")
    def test_link(self,fetch):
        data=dict(source_status="live",source_url="https://oshwhub.com/abc/def",bom_sources=[],
                  items=[dict(filename="bom.csv",url="https://"+host+"/bom.csv",access_kind="direct_artifact")
                         for host in ("example.org","oshwhub.com","oshwhub.com")])
        self.assertEqual(append_linked_tables(data)["bom_sources"][0]["rows"][0]["qty"],2)
        fetch.assert_called_once()
