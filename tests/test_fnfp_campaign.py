"""Synthetic mechanics only; no local detector evaluation, data or fitting."""
import copy
import hashlib
from pathlib import Path
import pytest
from spanver import ensemble, multispan
from tools import campaign_fnfp


@pytest.mark.parametrize('protected', [False, True])
def test_campaign_refuses_before_registry_model_or_cache_io(monkeypatch, protected):
    monkeypatch.setenv('GITHUB_ACTIONS', 'true' if protected else 'false')
    if protected:
        monkeypatch.setenv('SPANVER_ACCEPTANCE', '1')
    else:
        monkeypatch.delenv('SPANVER_ACCEPTANCE', raising=False)
    monkeypatch.setattr(campaign_fnfp, 'load_registry', lambda *a, **k: pytest.fail('forbidden IO'))
    with pytest.raises(SystemExit) as error:
        campaign_fnfp.main(['--feature-cache', 'not-opened'])
    assert error.value.code == 2


def test_class_change_only_updates_the_named_class_and_never_input():
    original = {'thresholds': dict.fromkeys(ensemble.FAMILIES, .4), 'primary_length_power': .05}
    saved = copy.deepcopy(original)
    changed = campaign_fnfp.change(original, 'cut:number', .2)
    assert changed['thresholds']['number'] == .2
    assert all(changed['thresholds'][f] == .4 for f in ensemble.FAMILIES if f != 'number')
    powered = campaign_fnfp.change(changed, 'power:entity', .1)
    assert powered['primary_length_power_by_type'] == {'entity': .1}
    assert original == saved


def test_type_specific_localization_changes_priority_not_risk_or_coordinates():
    p = {'decoder': multispan.EVIDENCE4, 'gate': 0., 'margin': .01,
         'thresholds': dict.fromkeys(ensemble.FAMILIES, .2), 'primary_length_power': 0.,
         'split_coverage': .8, 'split_risk_drop': .15, 'secondary_strength': 1.,
         'minimum_content_words': 2, 'addition_support_cutoff': 1.,
         'split_min_alignment': .5, 'minimum_novel_words': 2.}
    evidence = {'content_words': 4, 'aligned_content_recall': .5,
                'operator_difference': False, 'role_difference': False, 'explicit_kind': None}
    rows = [dict(start=0,end=199,risk=.7,precision_type='number',precision_evidence=evidence),
            dict(start=20,end=22,risk=.95,precision_type='entity',precision_evidence=evidence)]
    table = {'gate_probability':1.,'rows':rows,'atomic_spans':set()}
    control = multispan.decode(table,p)
    assert control[0]['start'] == 20
    assert multispan.decode(table,dict(p,primary_length_power_by_type={})) == control
    result = multispan.decode(table,dict(p,primary_length_power_by_type={'number':.1}))
    assert (result[0]['start'],result[0]['end'],result[0]['risk']) == (0,199,.7)


def test_multierror_fixture_remains_exactly_the_preselection_freeze():
    # Permanent authored oracle bytes, never rewritten to match a new model.
    root = Path(__file__).parent.parent
    import json
    evidence = json.loads((root/'data/decoder_selection_evidence.json').read_text())
    path = root/'tests/fixtures/multierror_dev_v3.json'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == evidence['dev_files_sha256'][path.name]


def test_source_inventory_does_not_count_missing_text_as_verified(tmp_path):
    import json
    from tools.audit_training_sources import inventory
    path=tmp_path/'proposed.jsonl'
    path.write_text(json.dumps({'document_text':'Учебный документ.', 'model_output':'abcdef',
        'spans':[{'start':1,'end':3},{'start':4,'end':5,'text':'ef'},{'start':0,'end':9,'text':'bad'}]})+'\n')
    result=inventory(path,set())['counts']
    assert result['invalid_coordinates']==1
    assert result['span_text_missing']==1
    assert result['span_text_equality_checks']==1
    assert result.get('span_text_mismatch',0)==0
    assert result['inclusive_nonempty_slices']==2


def test_source_audit_refuses_local_before_source_or_registry(monkeypatch):
    from tools import audit_training_sources
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    monkeypatch.setattr(audit_training_sources,'load_approved_freeze',lambda:pytest.fail('forbidden IO'))
    with pytest.raises(SystemExit) as error:
        audit_training_sources.main([])
    assert error.value.code==2


def test_cached_confusions_equal_full_evaluator_despite_fragment_metadata():
    from spanver.evaluate import metrics
    from tools.tune_type_thresholds import counts,raw_from_counts
    pairs=[{'pair_id':'mechanical-only','model_output':'Учебный пример.','document_text':'',
            'spans':[{'start':0,'end':14}]}]
    raw=metrics(pairs,lambda p:[{'start':0,'end':14}])
    assert 'universe_version' in raw['fragment_candidate_level']
    rebuilt=raw_from_counts(counts(raw))
    assert campaign_fnfp.matrices(raw)==rebuilt


def test_every_head_can_explore_two_axis_bridge_even_without_legacy_opt_in(monkeypatch):
    # Synthetic policy-state machine, not model/data quality. A new head starts
    # below the old floor and needs TWO different class cuts to restore it.
    class ToyEvaluator:
        def __init__(self,val,dev,tables,base,floor=None):
            self.calls=0;self.control=self.measure(base)
        def measure(self,policy):
            self.calls+=1
            score=.41+.02*(policy['thresholds']['number']==0)+.06*(policy['thresholds']['entity']==0)
            return {'val':{'span_level':{'f1':score}},'dev':{'old':{'passed':28},'multi':{'passed':18}}}
        def feasible(self,result):return result['val']['span_level']['f1']>=.48
        def key(self,result):return int(self.feasible(result)),result['val']['span_level']['f1']
    monkeypatch.setattr(campaign_fnfp,'Evaluator',ToyEvaluator)
    monkeypatch.setattr(campaign_fnfp,'breakpoints',lambda *a,**k:[0.,1.])
    base={'thresholds':dict.fromkeys(ensemble.FAMILIES,1.),'primary_length_power':.1}
    strict,result,receipt=campaign_fnfp.class_search([],[],{},base,exact=False)
    assert strict['thresholds']['number']==strict['thresholds']['entity']==0
    assert receipt['inherited_floor_used'] is False
    searched,result,receipt=campaign_fnfp.class_search([],[],{},base,exact=False,
        explore_infeasible=True,threshold_passes=2)
    assert searched['thresholds']['number']==searched['thresholds']['entity']==0
    assert receipt['feasible'] is True
    assert receipt['stages'][1]['accepted'] and receipt['stages'][1]['feasible'] is False
    assert receipt['stages'][2]['accepted'] and receipt['stages'][2]['feasible'] is True
    assert receipt['accepted_scope'].startswith('candidate search path only')
