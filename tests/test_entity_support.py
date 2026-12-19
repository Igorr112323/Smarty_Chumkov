from spanver.entity_support import canonical_text, names, compatible_roles
from spanver.precision import Context, apply


def analysed(answer, document):
    return Context(answer, document, {'number_window': 5, 'number_context_overlap': .5}).analyse(
        {'start': 0, 'end': len(answer)-1, 'text': answer})


def test_aliases_are_equivalence_not_relation_facts():
    assert canonical_text('Российской Федерации') == canonical_text('РФ') == canonical_text('России')
    assert canonical_text('в Санкт-Петербурге') == canonical_text('в СПб')
    assert analysed('РФ поставляет древесину.', 'Россия поставляет древесину.')['supported_entities']
    assert not analysed('РФ поставляет алмазы.', 'Россия поставляет древесину.')['supported_entities']
    assert not analysed('США поставляет древесину.', 'Россия поставляет древесину.')['supported_entities']


def test_supported_entity_subset_and_spelling():
    assert analysed('Петров написал письмо.', 'Петров написал письмо в Казани.')['supported_entities']
    assert analysed('Заседание прошло в СПб.', 'Заседание прошло в Санкт-Петербурге.')['supported_entities']
    assert not analysed('Заседание прошло в Казани.', 'Заседание прошло в Санкт-Петербурге.')['supported_entities']
    assert not analysed('Петров написал письмо.', 'Петров не написал письмо.')['supported_entities']
    assert not analysed('Петров изготовил 800 рам.', 'Петров изготовил 300 рам.')['supported_entities']


def test_common_initial_capital_is_not_a_missing_entity():
    assert names('Склад обслуживает магазины.') == set()
    assert names('Ремонт завершили рабочие.') == set()
    assert 'entityaliasru' in names('Россия участвует в выставке.')


def test_name_presence_does_not_support_role_inversion():
    assert not compatible_roles('Иван ударил Петра.', 'Пётр ударил Ивана.')
    assert not analysed('Иван ударил Петра.', 'Пётр ударил Ивана.')['supported_entities']
    assert compatible_roles('Петров является директором компании.', 'Директор компании — Петров.')
    assert analysed('Петров является директором компании.', 'Директор компании — Петров.')['supported_entities']


def test_entity_filter_keeps_raw_ranker_scores_and_coordinates():
    answer='Совещание прошло в СПб.'
    row={'start': 0, 'end': len(answer)-1, 'text': answer, 'risk': .8, 'features': [0]*17}
    table={'rows': [row], 'config': {}, 'gate': 0, 'gate_probability': 1}
    result=apply(table, answer, 'Совещание прошло в Санкт-Петербурге.', {'stages':['entities']})
    assert result['rows']==[] and table['rows']==[row]
