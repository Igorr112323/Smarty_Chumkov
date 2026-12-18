import unittest
from spanver.factmap import detect

class FactMapSynthetic(unittest.TestCase):
    def test_number(self):
        answer='Арендатор оплачивает аренду в течение 20 дней.'
        spans=detect('Арендатор оплачивает аренду в течение 10 дней.',answer)
        self.assertEqual([answer[x['start']:x['end']+1] for x in spans],['20 дней'])
    def test_modal(self):
        answer='Арендатор вправе оплатить аренду.'
        spans=detect('Арендатор обязан оплатить аренду.',answer)
        self.assertEqual([x['rules'] for x in spans],[['MODAL-RIGHT-OBLIGATION']])
    def test_no_anchor_and_tie(self):
        self.assertEqual(detect('Совсем другая вещь стоит 3 рубля.','Арендатор оплачивает аренду 8 рублей.'),[])
        self.assertEqual(detect('Арендатор оплачивает аренду 3 рубля. Арендатор оплачивает аренду 4 рубля.','Арендатор оплачивает аренду 8 рублей.'),[])
    def test_date_and_same(self):
        self.assertFalse(detect('Поставщик передает товар 01.02.2025.', 'Поставщик передает товар 01.02.2025.'))
        self.assertTrue(detect('Поставщик передает товар 01.02.2025.', 'Поставщик передает товар 02.02.2025.'))

if __name__=='__main__':unittest.main()

class AdditionalRulesSynthetic(unittest.TestCase):
    def test_unit(self):
        p=detect('Арендатор оплачивает аренду 5 рублей.', 'Арендатор оплачивает аренду 5 дней.')
        self.assertIn('NUM-UNIT', {r for x in p for r in x['rules']})
    def test_negation(self):
        p=detect('Арендатор не оплачивает аренду.', 'Арендатор оплачивает аренду.')
        self.assertIn('NEGATION', {r for x in p for r in x['rules']})
    def test_scope(self):
        p=detect('Арендатор оплачивает все расходы.', 'Арендатор оплачивает некоторые расходы.')
        self.assertIn('SCOPE-QUANTIFIER', {r for x in p for r in x['rules']})
    def test_condition(self):
        p=detect('Арендатор оплачивает расходы если наступило событие.', 'Арендатор оплачивает расходы.')
        self.assertIn('CONDITION-OMISSION', {r for x in p for r in x['rules']})
    def test_role(self):
        p=detect('Арендатор обязан оплатить расходы по договору.', 'Арендодатель обязан оплатить расходы по договору.')
        self.assertIn('PARTY-ROLE', {r for x in p for r in x['rules']})
