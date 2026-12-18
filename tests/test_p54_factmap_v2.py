import unittest
from spanver.factmap_v2 import detect

class Synthetic(unittest.TestCase):
    def test_clause(self):
        a='Арендатор оплачивает аренду 20 дней, затем получает квитанцию.'
        p=detect('Арендатор оплачивает аренду 10 дней.',a)
        self.assertEqual(a[p[0]['start']:p[0]['end']+1],'Арендатор оплачивает аренду 20 дней')
    def test_synonym(self):
        a='Арендатор может оплатить расходы.'
        self.assertTrue(detect('Арендатор должен оплатить расходы.',a))
    def test_tie_abstains(self):
        d='Арендатор оплачивает аренду 3 рубля. Арендатор оплачивает аренду 4 рубля.'
        self.assertEqual(detect(d,'Арендатор оплачивает аренду 8 рублей.'),[])
    def test_no_contradiction(self):
        d='Поставщик передает товар 01.02.2025.'
        self.assertEqual(detect(d,d),[])
    def test_qualifier(self):
        d='Арендатор не оплачивает расходы.';a='Арендатор оплачивает расходы.'
        self.assertIn('NEGATION', {k for s in detect(d,a) for k in s['rules']})

if __name__=='__main__':unittest.main()
