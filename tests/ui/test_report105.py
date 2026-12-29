import io
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from src.ui.local105 import describe,read
from src.ui.workshop import Bridge


def archive(filename):
    bio=io.BytesIO()
    with zipfile.ZipFile(bio, "w") as z:
        z.writestr(filename,b"Z"*200)
        z.writestr("main.c","void app_main(){}")
    return bio.getvalue()


class UserReport(unittest.TestCase):
    def test_local_zip(self):
        with TemporaryDirectory() as tmp:
            p=Path(tmp)/"bundle.zip"
            with zipfile.ZipFile(p, "w") as z:
                z.writestr("tools/setup.exe",b"X"*(9*1024**2))
                z.writestr("fw/bk7258-wifi-ethernet-all-app.bin",b"Z"*200)
                z.writestr("source/main.c","void app_main(){}")
            info=describe(p.name,read(p))
            self.assertTrue(any(r["name"].endswith(".bin") for r in info["programs"]))
            self.assertTrue(info["symbols"])
            self.assertEqual(info["items"][0][-1],"仅目录")

    def test_secret_and_path(self):
        with self.assertRaises(ValueError):
            describe("bundle.zip",archive("../escape.bin"))
        info=describe("bundle.zip",archive("secret.bin"))
        self.assertFalse(any(r["name"].endswith(".bin") for r in info["programs"]))

    def test_picker(self):
        from webview.util import parse_file_type
        def choose(*args,**kwargs):
            parse_file_type(kwargs["file_types"][0])
            return []
        b=SimpleNamespace(state={"id":1},_main=SimpleNamespace(create_file_dialog=choose))
        for op in ("table105","source"):
            self.assertEqual(Bridge.library84(b,1,op),{"cancel":True})
