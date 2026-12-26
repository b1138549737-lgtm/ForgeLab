from types import SimpleNamespace
import io,json,zipfile,unittest
from .keypad import layout


class KeypadTest(unittest.TestCase):
    def sample(self,via):
        blob=io.BytesIO()
        with zipfile.ZipFile(blob,'w') as z:
            z.writestr('k/info.json',json.dumps({'layouts':{'LAYOUT':{'layout':[{'matrix':[0,1],'w':2}]}}}))
            z.writestr('k/a_via.json',json.dumps({'layouts':{'keymap':[via]}}))
            z.writestr('k/config.h','#define RGB_MATRIX_LED_COUNT 1')
        return SimpleNamespace(fw_blobs={'app.zip':blob.getvalue()},blocks={'P1':'定位板卫星轴'})

    def test_width(self):
        q=layout(self.sample([{'w':2},'0,1']))
        self.assertEqual(q['matrix']['0,1'],(2,1))
        self.assertEqual(q['led'],1)

    def test_disagreement(self):
        self.assertIsNone(layout(self.sample(['0,1'])))
        self.assertIsNone(layout(self.sample([{'w':2},'0,2'])))
