"""Supervision construction and pre-IO guards, never local quality/fits."""
import copy
import pytest
from tools import campaign_augmentation as aug, train_campaign_head as trainer


def toy_train():
    docs=[
        'Опыт в Москве содержит более 12 различных исправных деталей.',
        'Насос в Казани работает при температуре менее 35 градусов.',
        'Узел в Омске не является частью старого привода на площадке.',
        'Анализ в Перми включает примерно 27 отдельных образцов сплава.',
    ]
    return [dict(pair_id='toy-train-'+str(i),split='train',document_text=doc)for i,doc in enumerate(docs)]


def test_training_synthesis_is_deterministic_and_pure_with_all_donors():
    original=toy_train();saved=copy.deepcopy(original)
    pairs,report=aug.generate(original)
    assert original==saved
    assert (pairs,report)==aug.generate(list(reversed(original)))
    assert report['types'].keys()=={'entity','number','scope','contradiction','unsupported_addition'}
    assert report['all_donors_in_input_train'] is True
    assert report['val_dev_acceptance_or_held_used'] is False
    assert report['pairs']==len(pairs)>len(original)*4
    aug.validate(pairs,{p['pair_id']for p in original})
    entity=next(p for p in pairs if p['synthetic_label_rule']=='single_entity')
    assert len(entity['derived_from_pair_ids'])>=2


def test_two_error_gold_is_constructed_by_concatenation_not_first_text_match():
    pairs,_=aug.generate(toy_train())
    multiple=[p for p in pairs if p['synthetic_label_rule']=='two_independent_errors_with_clean_context']
    assert multiple
    for pair in multiple:
        assert len(pair['spans'])==2
        one,two=pair['spans'];gap=pair['model_output'][one['end']+1:two['start']].strip()
        assert gap and gap in pair['document_text']
        for s in pair['spans']:
            assert s['text']not in pair['document_text']
            assert pair['model_output'][s['start']:s['end']+1]==s['text']
    text,spans=aug.joined([('повтор',None),('повтор','entity')])
    assert spans==[dict(start=7,end=12,text='повтор',type='entity')]


def test_exact_clean_rows_are_supported_and_negation_is_at_a_real_verb():
    pairs,_=aug.generate(toy_train())
    for p in pairs:
        rule=p['synthetic_label_rule']
        if rule.endswith('exact_clean'):
            assert p['model_output']==p['document_text'] and p['spans']==[]
    negatives=[p for p in pairs if p['synthetic_label_rule']=='single_contradiction']
    assert any('не содержит' in p['model_output']for p in negatives)
    assert any('не работает' in p['model_output']for p in negatives)
    assert any('не является' in p['document_text'] and 'не является'not in p['model_output']for p in negatives)


@pytest.mark.parametrize('bad',[[],[{'pair_id':'bad','split':'val'}],[{'pair_id':'bad','split':'held'}]])
def test_generator_does_not_accept_nontrain_inputs(bad):
    with pytest.raises(ValueError,match='train'):aug.generate(bad)


@pytest.mark.parametrize('actions,event,protected',[
    ('false','workflow_dispatch',''),('true','workflow_dispatch','1'),('true','schedule',''),
])
def test_refit_guard_precedes_any_data_or_model_io(monkeypatch,actions,event,protected):
    monkeypatch.setenv('GITHUB_ACTIONS',actions);monkeypatch.setenv('GITHUB_EVENT_NAME',event)
    monkeypatch.setenv('SPANVER_ACCEPTANCE',protected)
    monkeypatch.setattr(trainer,'load_registry',lambda *a,**kw:pytest.fail('forbidden data access'))
    monkeypatch.setattr(trainer,'fit',lambda *a:pytest.fail('forbidden model fitting'))
    with pytest.raises(SystemExit) as error:trainer.main(['--feature-cache','not-opened'])
    assert error.value.code==2
