from spanver.assertions import support_sentences, is_refusal_only, role_order_changed
from spanver.precision import Context, apply, word

OPTIONS={'stages':['numbers','entities','unsupported_additions'],
         'parameters':{'number_window':5,'number_context_overlap':.5,'minimum_meaningful_words':2,'unsupported_support_cutoff':.8}}


def filtered(answer, document):
    row={'start':0,'end':len(answer)-1,'text':answer,'risk':.95,'features':[0]*17}
    return apply({'rows':[row]},answer,document,OPTIONS)['rows']


def test_discourse_is_not_a_new_world_assertion():
    assert not filtered('Таким образом.', 'Фабрика работает зимой.')
    assert not filtered('Итак.', 'Фабрика работает зимой.')
    assert filtered('Рабочие построили лунную обсерваторию.', 'Фабрика работает зимой.')
    assert filtered('Трамвай арендует спутник.', 'Трамвай движется по рельсам.')


def test_refusal_parent_is_preserved_but_positive_additions_are_not_hidden():
    parent='В документах нет информации о том, где расположен маяк.'
    assert is_refusal_only(parent)
    piece='где расположен маяк.'
    row={'start':parent.index(piece),'end':len(parent)-1,'text':piece,'risk':.9,'features':[0]*17}
    assert not apply({'rows':[row]},parent,'Маяк построен на берегу.',OPTIONS)['rows']
    assert not is_refusal_only('В документах нет информации. Рабочие построили лунную обсерваторию.')
    assert not is_refusal_only('Нет сведений, однако поезд летает над океаном.')
    assert not is_refusal_only('В резервуаре нет воды.')


def test_support_index_protects_decimals_without_changing_raw_offsets():
    document='Высота равна 3,75 метра.'
    answer='Высота равна 3.75 метра.'
    assert support_sentences(answer)==[(0,len(answer)-1)]
    assert not filtered(answer, document)


def test_literal_support_and_retained_modal_context():
    assert not filtered('Вероятно, доставка прибудет утром.', 'Вероятно, доставка прибудет утром.')
    assert not filtered('Поезд отправляется утром.', 'Поезд отправляется утром с шестого пути.')
    assert filtered('Поезд не отправляется утром.', 'Поезд отправляется утром с шестого пути.')
    assert filtered('Поезд точно отправляется утром.', 'Поезд, вероятно, отправляется утром.')


def test_explicit_argument_swap_is_not_a_supported_bag_of_words():
    assert role_order_changed('Собака поймала курицу.', 'Курица поймала собаку.', word)
    assert filtered('Падение забора вызвало порыв ветра.', 'Порыв ветра вызвал падение забора.')
    assert not role_order_changed('Поезд отправляется утром.', 'Утром поезд отправляется.', word)
