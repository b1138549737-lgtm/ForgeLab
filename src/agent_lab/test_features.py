from unittest import TestCase
from .features import apply, catalog, compatible


class Features(TestCase):
    def test_pairs(self):
        for a,b in [('电池座','电池'),('PS2手柄','PS2手柄接收器'),('10K','20K 电阻'),('驱动电机','电机驱动模块'),('DHT11温湿度','DHT22温湿度'),('S8050','S8550')]:
            self.assertFalse(compatible(a,b))
        self.assertTrue(compatible('DHT11','DHT11温湿度传感器'))

    def merge(self,ids,counts=(1,1)):
        k=dict(lines=[],preview=[],materials=[
            dict(item='DHT11',kind='外购',quote='DHT11',ref='P1',amount_hint=c,unit='个')
            for c in counts])
        plan=dict(catalog=catalog(k),links=[dict(ids=g,name='DHT11',need='基础',features=[],reason='温湿度') for g in ids])
        return apply(k,dict(feature_plan=plan))

    def test_duplicate(self):
        k=self.merge([['X0','X1']])
        self.assertEqual(k['mergedClaims'],1)
        self.assertEqual(k['materials'][0]['amount_hint'],1)
        self.assertEqual(len(k['materials'][0]['usage']['sources']),2)

    def test_conflict(self):
        x=self.merge([['X0','X1']],(2,1))['materials'][0]
        self.assertTrue(x['usage']['conflict'])
        self.assertNotIn('amount_hint',x)

    def test_bad_reference(self):
        for ids in [[['X1','X3']],[['X0','X1'],['X1']]]:
            self.assertEqual(self.merge(ids)['mergedClaims'],0)

    def test_sku_preserves_positions(self):
        from .features import consolidate
        def row(ref):
            return dict(code='C123',spec='排针',model='HDR',pkg='P',qty=1,parts=['B01 '+ref+' × 1板 = 1'])
        out=consolidate(dict(lines=[row('U1'),row('U2'),row('U2')]))
        self.assertEqual(len(out['lines']),2)
        self.assertEqual(out['lines'][0]['qty'],2)
        self.assertTrue(all(x['check'] for x in out['lines']))
