import unittest
from .reader import Library
from .coverage import seed,coverage


class TestCoverage(unittest.TestCase):
    def test_mix(self):
        lib=Library()
        for prefix in 'PTAS':
            lib.add(prefix,['x'*2100]*6)
        got=seed(lib)
        self.assertEqual(set('PTAS'),{key[0] for key in got})
        self.assertLessEqual(sum(map(len,got.values())),11000)
        self.assertEqual(coverage(lib)['sent'],0)

    def test_failed_round_is_not_counted(self):
        lib=Library()
        lib.add('P',['source'])
        lib.add('T',['table'])
        result=coverage(lib,{'passes':[{'read':['P1']},{'read':['T2'],'failure':'timeout'}]})
        self.assertEqual((result['sent'],result['total']),(1,2))
        self.assertEqual(result['failed'],['制作'])
