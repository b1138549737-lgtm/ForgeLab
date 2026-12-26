import base64
import io
import unittest
from PIL import Image, UnidentifiedImageError
from src.agent_lab.part_reader import classify


class TestParts(unittest.TestCase):
    def test_labels(self):
        f = io.BytesIO()
        Image.new("RGB", (80,80)).save(f, "JPEG")
        pic = "data:image/jpeg;base64," + base64.b64encode(f.getvalue()).decode()
        def fake(*args):
            return '{"labels":["C5299908","<script>"],"families":["芯片","操作说明"]}', None
        self.assertEqual(classify(pic,"fake",fake),dict(labels=["C5299908"],families=["芯片"]))

    def test_bad_image(self):
        with self.assertRaises(UnidentifiedImageError):
            classify("data:image/jpeg;base64,AA==","fake",lambda *args:self.fail())
