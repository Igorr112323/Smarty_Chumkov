"""Authored editorial tests; no corpus, model, training, or new measurement."""
import ast
import copy
from pathlib import Path
import pytest
from tools import stage1_report as r


def metric():
    return {'span_level':{'tp':2,'fp':1,'fn':1,'tn':None,'f1':.6,'precision':.6,'recall':.6,'fpr':None},
            'token_level':{'tp':2,'fp':1,'fn':1,'tn':4,'f1':.6,'fpr':.2}}


def stats():
    return {'SpanF1':{'point':.6,'CI95_percentile':[.4,.8]},'tokenFPR':{'point':.2,'CI95_percentile':[.1,.4]}}


def synthetic_sources():
    s={'noise':{'pair_bootstrap':{'arms':{}}}}
    for group in ('phaseS','curriculum','oof','contract','qc','final_silver','final_stack'):
        names=[f'authored-{i}' for i in range(50)] if group=='phaseS' else ['fresh_common_control'] if group=='curriculum' else ['authored']
        key='arms' if group in {'phaseS','curriculum','final_silver','final_stack'} else 'OOF_arms'
        s[group]={key:{name:{'val' if group in {'phaseS','curriculum'} else 'OOF':metric()} for name in names}}
        if group=='phaseS':s['noise']['pair_bootstrap']['arms']={name:stats() for name in names}
        elif group=='curriculum':s[group]['uncertainty']={'control':stats()}
        else:s[group]['primary_uncertainty' if group=='qc' else 'uncertainty']={'primary_document_source_components':{'arms':{name:stats() for name in names}}}
    s['adapter']={'cells':[{'adapter_weight':0.,'val':metric()},{'adapter_weight':.1,'val':metric()}]}
    s['encoder177']={'val':metric()};s['paired']={'best_positive':{'val':metric()}}
    return s


def test_catalog_copies_metrics_without_recomputing_them():
    s=synthetic_sources();before=copy.deepcopy(s);rows=r.catalog(s)
    assert len(rows)>=50 and s==before
    assert rows[0]['metric']==metric()
    assert rows[0]['F1_CI']==[.4,.8] and rows[0]['FPR_CI']==[.1,.4]
    assert all('refit' not in row['unit'] for row in rows)


def test_zero_weight_adapter_not_an_active_success():
    rows=r.catalog(synthetic_sources())
    active=[row for row in rows if row['group']=='V2 adapter']
    assert len(active)==1 and 'beta=0.1' in active[0]['configuration']
    assert active[0]['F1_CI'] is None


def test_own_historical_CI_not_invented_from_noise_control():
    rows=r.catalog(synthetic_sources())
    for row in rows:
        if row['group'] in {'V2 adapter','V3 encoder','V5 genuine CE'}:
            assert row['F1_CI'] is None and row['FPR_CI'] is None


def test_less_than50_measured_configurations_is_not_padded():
    s=synthetic_sources();s['phaseS']['arms']={'authored-0':{'val':metric()}}
    with pytest.raises(ValueError,match='50'):r.catalog(s)


def test_complete_matrix_and_scoped_closures():
    text,items=r.matrix({}, {15:{'state':'closed'},26:{'state':'closed'},25:{'state':'open'}})
    assert len(items)==54
    names={i['id'] for i in items}
    assert {f'M{i}' for i in range(1,21)}<=names
    assert {f'D{i}' for i in range(1,13)}<=names
    assert {f'I{i}' for i in range(1,11)}<=names
    assert {f'ТЗ{i}' for i in range(1,10)}<=names
    assert 'CLOSED SCOPED' in text and 'CLOSED STRUCTURAL' in text
    assert 'ЖДЁТ PERMISSIONS' in text
    assert next(i for i in items if i['id']=='M8')['tracker_state']=='closed'
    assert next(i for i in items if i['id']=='M19')['tracker_state']=='closed'


def test_all_requirement_evidence_names_are_registered():
    registry=r.load(r.ROOT/'data/stage1_requirements.json')
    for item in registry['items']:
        assert item['evidence_sources']
        assert set(item['evidence_sources'])<=set(r.SOURCES)|{'modern'}
        assert item['scope_and_remaining']


def test_technical_spec_not_replaced_by_pair_F1():
    registry=r.load(r.ROOT/'data/stage1_requirements.json')
    item=next(i for i in registry['items'] if i['id']=='ТЗ6')
    assert 'Span F1' in item['requirement'] and 'tokenFPR' in item['requirement']
    assert item['status']=='FAIL / NOT ACCEPTED'


def test_speed_reads_actual_cold_and_worst_samples_not_init_or_median():
    source={'bases':{'retained-ensemble':{'variants':{
        'authored':{'benchmark':{'backend':'model','scenarios':[
          {'scenario':'answer-1000','max_seconds':.048,'median_seconds':.001,'cold_seconds':1.,'initialization':.9},
          {'scenario':'answer-50000','max_seconds':.32,'cold_seconds':1.82,'median_seconds':.01}]}}
    }}},'provenance':{'run_id':'123','run_url':'https://github.com/example/actions/runs/123'}}
    text=r.speed_markdown({'v5_repair':source})
    assert '1.820000' in text and '0.048000' in text and '0.320000' in text
    assert '0.001000' not in text and '0.010000' not in text
    assert '.025/.8/45' in text and '.03/1/60' in text and 'cold50k≤1' in text


def test_speed_missing_scenario_is_not_filled_with_zero():
    source={'bases':{'retained-ensemble':{'variants':{'authored':{'benchmark':{'backend':'model','scenarios':[]}}}}}}
    with pytest.raises(StopIteration):r.speed_markdown({'v5_repair':source})


def test_no_corpus_model_or_bootstrap_imports_in_editorial_generator():
    tree=ast.parse((r.ROOT/'tools/stage1_report.py').read_text())
    forbidden=('torch','numpy','sklearn','transformers','spanver.evaluate','tools.final_numeric_v6','tools.bootstrap_v6','tools.freeze_data')
    for node in ast.walk(tree):
        if isinstance(node,ast.Import):assert all(not any(a.name.startswith(x) for x in forbidden) for a in node.names)
        if isinstance(node,ast.ImportFrom):assert not any((node.module or '').startswith(x) for x in forbidden)


def test_reporting_language_does_not_claim_independent_studies():
    s=synthetic_sources();text=r.catalog_markdown(r.catalog(s),s)
    assert 'не** столько независимых' in text or 'не** столько' in text
    assert 'exact process refits не добавляются' in text
    assert 'не рассчитан' in text


def test_publication_is_not_a_reporting_side_effect():
    source=(r.ROOT/'tools/stage1_report.py').read_text()
    assert 'gh release' not in source and 'gh pr merge' not in source
    assert 'release_operations_performed' in source
