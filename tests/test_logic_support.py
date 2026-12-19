from spanver.logic_support import canonical_word, compare
from spanver.russian_stem import russian_stem
from spanver.module import STOPWORDS, TOKEN_RE, normalize


def content(text):
    return [canonical_word(m.group()) for m in TOKEN_RE.finditer(normalize(text)) if m.group() not in STOPWORDS]


def result(answer, document):
    return compare(answer, document, content)


def test_morphology_without_phrase_or_fact_tables():
    for a,b in [('двигатель','двигателю'),('жидкое','жидкого'),('требует','требуется'),
                ('собака','собаку'),('почва','почве'),('фонарь','фонаря')]:
        assert russian_stem(a)==russian_stem(b), (a,b)
    assert russian_stem('архив') != russian_stem('актив')


def test_preserved_negation_is_not_contradiction_and_inverted_is_explicit():
    assert result('Жидкое топливо двигателю не требуется.', 'Двигатель не требует жидкого топлива.')['logical_support']
    assert result('Насос не пропускает масло.', 'Насос пропускает масло.')['explicit_kind']=='contradiction'
    assert result('Вход запрещён рабочим.', 'Вход разрешён рабочим.')['explicit_kind']=='contradiction'
    assert not result('Вход разрешён рабочим.', 'Вход разрешён рабочим.')['explicit_kind']
    assert not result('Насос относится к оборудованию.', 'Камень лежит в резервуаре.')['explicit_kind']


def test_wording_difference_does_not_prove_inversion():
    assert not result('Мастерская ремонтирует станки.', 'Мастерская производит детали.')['explicit_kind']
    assert not result('Возможно, заседание состоится летом.', 'Возможно, заседание состоится летом.')['explicit_kind']
    assert not result('В Казани открылась выставка.', 'Выставка открылась в Казани.')['explicit_kind']
    assert result('Заседание точно состоится летом.', 'Предположительно, заседание состоится летом.')['explicit_kind']=='scope'
    assert result('В конкурсе участвовало более 80 учеников.', 'В конкурсе участвовало менее 80 учеников.')['explicit_kind']=='scope'


def test_causal_direction_with_new_subjects_and_derivations():
    assert result('Нагрев привёл к повышению температуры.', 'Из-за нагрева температура повысилась.')['causal_support']
    assert result('Перегрузка привела к снижению скорости.', 'Вследствие перегрузки скорость снизилась.')['logical_support']
    assert result('Падение ограды вызвало порыв ветра.', 'Порыв ветра вызвал падение ограды.')['causal_inversion']
    assert result('Понижение температуры привело к нагреву.', 'Из-за нагрева температура понизилась.')['explicit_kind']=='contradiction'
    assert not result('Нагрев привёл к повышению массы.', 'Из-за нагрева температура повысилась.')['logical_support']


def test_fast_operator_projection_is_identical_to_frozen_features():
    from spanver.claim_evidence import describe
    from spanver.precision import operators
    for text in ('Никогда не запрещено.', 'Нет сведений, но все пришли.', 'НЕ БОЛЕЕ 80 команд.',
                 'Не только вода, но и масло.', 'Вероятно, запуск состоится зимой.', 'Документ.'):
        old=describe(text)
        assert operators(text)==(bool(old['negation']),frozenset(old['scopes']))
