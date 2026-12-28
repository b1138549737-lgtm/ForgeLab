import unittest
from unittest.mock import patch
from src.agent_lab import catalog93 as catalog
from src.eda.step93 import same_board


class CatalogTests(unittest.TestCase):
    def test_front(self):
        prefix = 'https://assets.lcsc.com/images/lcsc/400x400/ic_C123'
        title = '<title>ABC | IC | LCSC</title>'
        def image(link):
            return '<meta property="og:image" content="' + link + '">'
        front = prefix + '_front.jpg'
        page = title + image(prefix + '.jpg') + image(front)
        self.assertEqual(catalog.identify('C123', page), ('ABC', front))
        for bad in (front.replace('C123','C1234'),front.replace('assets.lcsc.com','example.org')):
            with self.assertRaises(ValueError):
                catalog.identify('C123', title + image(bad))

    @patch.object(catalog,'load',return_value=dict(model='ABC',photo='img'))
    def test_model(self, load):
        self.assertEqual(catalog.photo('../C123','ABC C123')['status'],'invalid')
        load.assert_not_called()
        self.assertEqual(catalog.photo('C123','ABC2 C123')['status'],'different')
        self.assertEqual(catalog.photo('C123','ABC C123')['status'],'ok')

    def test_snapshot(self):
        saved = dict(tag87='B',view59=dict(border=[1],layers=[2],pads={'C1':[[1]*8+[None]]}),
                     links57=[dict(ref='C1',side='top')],
                     groups61=[dict(label='ABC ABC C123',refs=['C1'],qty=1,valid=True)])
        fresh = dict(saved,view59=dict(saved['view59'],pads={'C1':[[1]*8]}),
                     groups61=[dict(saved['groups61'][0],label='ABC C123')])
        self.assertTrue(same_board(saved,fresh))
        self.assertFalse(same_board(saved,dict(fresh,view59=dict(fresh['view59'],layers=[3]))))
        self.assertFalse(same_board(saved,dict(fresh,links57=[dict(ref='C1',side='bottom')])))
        self.assertFalse(same_board(saved,dict(fresh,groups61=[dict(fresh['groups61'][0],qty=2)])))
