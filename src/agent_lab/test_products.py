from unittest import TestCase
from unittest.mock import patch
from .products import pick,extract,url,cards,CACHE


class ProductEvidence(TestCase):
    def test_candidates(self):
        self.assertEqual(pick('220','C0402',''),('C694268',True))
        self.assertEqual(pick('220','R0402',''),(None,True))
        self.assertEqual(pick('104','C0603_NEW','C123'),('C123',False))
        self.assertEqual(pick('TYPE-C','USB-C-12PIN',''),(None,True))

    def test_identity(self):
        with self.assertRaises(ValueError):url('C123?secret=1')
        with self.assertRaises(ValueError):extract('C123','<title>Other</title>LCSC Part # C1234 Package A Customer # Key Attributes B Datasheet')

    def test_mismatch(self):
        item=dict(code='C14663',model='x',spec='CAP CER 100nF',package='0402',url=url('C14663'))
        with patch('src.agent_lab.products.lookup',return_value=item):
            self.assertIn('missing',cards([['104','C0603','']],True)[0])
            item.update(package='0603')
            self.assertTrue(cards([['104','C0603','']],True)[0]['suggested'])
