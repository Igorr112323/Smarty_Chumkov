from spanver.precision import Context, apply, numeric_windows, number
from spanver import ranker


def opts(**kwargs):
    return {'stages':['numbers'], 'parameters':{'number_window':5,'number_context_overlap':.35,**kwargs}}


def row(text):
    return {'start':0,'end':len(text)-1,'text':text,'risk':.9,'features':[0]*17}


def test_number_support_requires_same_value_predicate_and_context():
    answer='Лицей изготовил 720 значков.'
    c=Context(answer,'Лицей выпустил 720 значков.',opts()['parameters'])
    assert c.analyse(row(answer))['supported_numbers']
    assert not Context(answer,'Лицей выпустил 270 значков.',opts()['parameters']).analyse(row(answer))['supported_numbers']
    assert not Context(answer,'Лицей выпустил 270 значков. В архиве 720 папок.',opts()['parameters']).analyse(row(answer))['supported_numbers']
    assert not Context(answer,'Лицей уничтожил 720 значков.',opts()['parameters']).analyse(row(answer))['supported_numbers']


def test_number_support_does_not_clear_negation_or_scope_change():
    answer='Доставка не заняла 45 минут.'
    assert not Context(answer,'Доставка заняла 45 минут.',opts()['parameters']).analyse(row(answer))['supported_numbers']
    answer='Доставка заняла более 45 минут.'
    assert not Context(answer,'Доставка заняла менее 45 минут.',opts()['parameters']).analyse(row(answer))['supported_numbers']


def test_number_normalization_and_raw_table_not_mutated():
    assert number('2 700') == number('2700')
    assert number('1,75') == number('1.75')
    text='Масса равна 98 килограммам.'
    table={'rows':[row(text)],'config':{},'gate':0,'gate_probability':1}
    filtered=apply(table,text,text,opts())
    assert filtered['rows']==[] and len(table['rows'])==1
