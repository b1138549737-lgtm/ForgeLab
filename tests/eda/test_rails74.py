import unittest

from src.eda.rails74 import classify, brief


def board(model, pins, **extras):
    parts = {}
    nets = {}
    for ref, mapping in dict(U1=pins, C1=['GND','VIN'], C2=['5V','GND'],**extras).items():
        values = {str(n):v for n,v in enumerate(mapping,1) if v}
        parts[ref] = dict(pins=values, sch=dict(model=model if ref=='U1' else ''))
        for n,v in values.items():
            nets.setdefault(v,dict(ends=[]))['ends'].append([ref,n,1,float(n)*8,1])
    return parts,nets


class Power(unittest.TestCase):
    def test_three(self):
        for args,kind in [
            (board('AMS1117-3.3RG',['GND','5V','VIN']),'线性稳压'),
            (board('MT3608',['SW','GND','FB','EN','VIN'],L1=['VIN','SW'],D1=['5V','SW']),'升压'),
            (board('MP1584EN-LF-P',['SW','EN','C','FB','GND','F','VIN'],D1=['SW','GND'],L1=['SW','5V']),'降压')]:
            r,=classify(*args)
            self.assertEqual(r['kind'],kind)
            self.assertEqual(r['points'][0]['red'][:2],['C1','2'])
            self.assertEqual(r['points'][1]['red'][:2],['C2','1'])
            self.assertNotIn('gap',str(brief([r])))

    def test_refuse_guess(self):
        a,n=board('MT3608',['SW','GND','FB','EN','VIN'],L1=['VIN','SW'],D1=['SW','5V'])
        self.assertFalse(classify(a,n))
        a,n=board('AMS1117',['GND','5V','VIN'])
        a['U1']['conflicts']=['1']
        self.assertFalse(classify(a,n))
        a['U1']['conflicts']=[]
        a['C1']['conflicts']=['2']
        self.assertFalse(classify(a,n)[0]['points'])
        a['U1']['sch']['model']='unknown'
        self.assertFalse(classify(a,n))

    def test_reject_generated_pin_path(self):
        from src.eda.rails74 import guard_reply
        snapshot=brief(classify(*board('MP1584EN-LF-P',['SW','EN','C','FB','GND','F','VIN'],D1=['SW','GND'],L1=['SW','5V'])))
        for word in ['U1 的 8 脚供电','U1.8','输入端 PIN 8','8→1']:
            result=guard_reply(snapshot,dict(kind='question',answer=word))
            self.assertNotIn(word,result['answer'])
            self.assertIn('C1.2',result['answer'])
        answer=dict(kind='question',answer='模拟输出 0.18 V 低于 5 V 线索。')
        self.assertEqual(guard_reply(snapshot,answer),answer)
        mixed=guard_reply(snapshot,{**answer,'action':'U1 的 8 脚'})
        self.assertEqual(mixed['answer'],answer['answer'])
        self.assertNotIn('8 脚',mixed['action'])
