# SPDX-License-Identifier: MIT
"""Authored adapter packets only; no real source/model/pool or API access."""
from copy import deepcopy
import json
import math

import pytest

from tools import v7_wave7_input_repairs as r,v7_wave7_selection as w
from tools.protocol_common import write_json,sha256,provenance
from tools.auto_v6_evidence import no_plaintext
from spanver import v7_self_score_qc as qc,v7_self_input_qc as coverage,v7_self_training as pseudo
from spanver.v7_inputs import digest
from test_v7_wave6_self_training import row,scores


def context(monkeypatch):
    monkeypatch.setenv('GITHUB_RUN_ID','321');monkeypatch.setenv('GITHUB_SHA','a'*40);monkeypatch.setenv('GITHUB_RUN_ATTEMPT','1')
    monkeypatch.setenv('SPANVER_SOURCE_SHA','a'*40)  # Authored fixtures only; never override real scientific provenance.


@pytest.mark.parametrize('fatal',[False,True])
def test_literal_nonfinite_and_truncated_teacher_scores_are_saved_before_QC_and_unrelated_errors_still_fail(tmp_path,monkeypatch,fatal):
    torch=pytest.importorskip('torch')
    from safetensors.torch import save_file
    from tools import v7_learning as l,v7_wave5 as old
    from tools import v7_engineering_pilot as engineering
    monkeypatch.setattr(engineering,'configure_cpu',lambda recipe:None)
    context(monkeypatch);monkeypatch.setattr(r.c,'OUT',tmp_path/'runtime')
    parents=[row(name) for name in ('valid','nonfinite','truncated','coverage-exclusion')]
    decisions={p['pair_id']:{'decision':coverage.CLASS if index==3 else 'eligible'} for index,p in enumerate(parents)}
    monkeypatch.setattr(r,'eligible_shard',lambda *_:(parents,parents[:3],decisions,{'original_pool_sha256':digest(parents)}))
    # Tiny tensor fixture substitutes only the immutable teacher transport and
    # forward pass. No optimizer, tokenizer, model download or corpus access.
    model=torch.nn.Linear(1,1,bias=False);model.weight.data.fill_(1.)
    def external(plan,name,path):
        path.mkdir(parents=True);save_file(model.state_dict(),str(path/'model.safetensors'))
        write_json(path/'pretrain.json',{'model_file':{'sha256':sha256(path/'model.safetensors')},
            'fit':{'complete_schedule':True,'optimizer_updates':5004,'committed_counts':{'gold_pairs':0},'final_model_sha256':l.tensor_sha(model.state_dict())}})
        return path
    monkeypatch.setattr(r.c,'external',external);monkeypatch.setattr(old,'provision',lambda _: (deepcopy(model),object(),{}))
    monkeypatch.setattr(l,'Encoded',lambda rows,tokenizer,path:None)
    base={p['pair_id']:scores(p['model_output'],[.01,.99,.01]) for p in parents[:3]}
    base['nonfinite']['probabilities'][1]=float('nan')
    base['truncated']['probabilities'].pop()
    if fatal:base['nonfinite']['offsets'].reverse()
    monkeypatch.setattr(l,'infer',lambda model,encoded,rows:deepcopy(base))
    published=[];staged=[]
    monkeypatch.setattr(r.c,'seal',lambda plan,path,name:staged.append((path,name)))
    def publish(report,name):no_plaintext(report);published.append(report)
    monkeypatch.setattr(r.c,'publish',publish)
    if fatal:
        with pytest.raises(r.Failure,match='FATAL_SCORE_CLASS'):r.self_label({}, {'recipe':{'CPU':{'threads':1,'interop_threads':1}}},0)
    else:r.self_label({}, {'recipe':{'CPU':{'threads':1,'interop_threads':1}}},0)
    directory=r.c.OUT/'self-labels';report=json.loads((directory/'result.json').read_text())
    assert report['all_pass'] is (not fatal) and report['fatal_unapproved_score_rows']==int(fatal)
    assert report['score_QC_whole_row_quarantines']==(1 if fatal else 2)
    assert report['valid_complete_finite_teacher_rows']==1 and report['explicit_input_QC_exclusions']==1
    assert report['admitted_before_own_A_drift_control']==1 and report['new_teacher_or_student_fits']==0
    assert report['score_QC_class_row_counts'][qc.NONFINITE]==1 and report['score_QC_class_row_counts'][qc.INCOMPLETE]==1
    admitted=r.c.read_jsonl(directory/'pseudo.jsonl');assert [p['parent_pair_id'] for p in admitted]==['valid']
    for teacher in pseudo.CONFIG['teachers']:
        values=torch.load(directory/(teacher+'-literal-raw-scores.pt'),map_location='cpu',weights_only=True)
        assert math.isnan(values['nonfinite']['probabilities'][1])
        assert len(values['truncated']['offsets'])!=len(values['truncated']['probabilities'])
        assert 'coverage-exclusion' not in values
    native=r.c.read_jsonl(directory/'native-only-score-QC-examples.jsonl')
    assert {p['original_row']['pair_id'] for p in native}=={'nonfinite','truncated'}
    assert len(published)==len(staged)==1


def test_native_previous_coverage_QC_with_failed_old15_guard_flag_is_adopted_without_retokenization_or_regenerating_pool(tmp_path,monkeypatch):
    from test_v7_self_input_qc import Tokenizer
    context(monkeypatch);monkeypatch.setattr(r.c,'OUT',tmp_path/'new')
    whole=[row('AUTHORED-'+str(i)) for i in range(2605)]
    whole[-1]['document_text']+='\u0306\u0306'
    eligible,decisions,proof=coverage.quarantine(whole,{'small':Tokenizer({'\u0306'}),'base':Tokenizer({'\u0306'})})
    source=tmp_path/'old-QC';pool=tmp_path/'old-pool';source.mkdir();pool.mkdir()
    r.c.write_jsonl(pool/'unlabeled.jsonl',whole)
    write_json(pool/'result.json',{'provenance':provenance(),'pool_file_sha256':sha256(pool/'unlabeled.jsonl')})
    r.c.write_jsonl(source/'input-admissibility-decisions.jsonl',decisions)
    write_json(source/'eligible-input-ids.json',[p['pair_id'] for p in eligible])
    proof.update(provenance=provenance(),all_pass=False,original_shard_failures={str(i):{'known_constant_error_message':None} for i in range(16)})
    proof['files']={p.name:{'sha256':sha256(p),'bytes':p.stat().st_size} for p in source.iterdir()}
    write_json(source/'result.json',proof)
    plan={'saved_final_self_input_QC':{'run_id':321,'head_sha':'a'*40,'artifact':{'id':1}},
          'saved_original_self_pool':{'run_id':321,'head_sha':'a'*40,'artifact':{'id':2}}}
    monkeypatch.setattr(r.saved,'downloaded',lambda spec:source if spec['artifact']['id']==1 else pool)
    monkeypatch.setattr(r.c,'seal',lambda *_:None);monkeypatch.setattr(r.c,'publish',lambda report,*_:no_plaintext(report))
    result=r.self_admit(plan,{})
    assert result['all_pass'] and result['eligible_unchanged_rows']==2604 and result['original_rows']==2605
    assert result['coverage_QC_adopted_without_retokenization'] and not result['original_pool_regenerated']
    assert result['old15_compound_score_guards_are_NOT_assumed_NaN']
    assert (r.c.OUT/'self-input-QC/unlabeled.jsonl').read_bytes()==(pool/'unlabeled.jsonl').read_bytes()
    (source/'eligible-input-ids.json').write_text('[]')
    with pytest.raises(r.Failure,match='QC_BYTES_DIFFER'):r.self_admit(plan,{})


def test_independent_input_terminal_does_not_turn_source_or_score_failures_into_weak_measured_models(tmp_path,monkeypatch):
    context(monkeypatch);monkeypatch.setattr(r.c,'OUT',tmp_path/'terminal')
    monkeypatch.setattr(w,'load_gold',lambda _:(__import__('test_v7_wave2').population(),{}))
    paths={}
    for stage in ('legal-source','self-label'):
        path=tmp_path/stage;path.mkdir();paths[stage]=path
        write_json(path/'context.json',{'provenance':provenance(),'plan_sha256':sha256(w.ROOT/w.PLAN),'stage':stage,'all_pass':False,'failed_quality':None})
    monkeypatch.setattr(r.c,'artifacts',lambda _:{'v7-wave7-status-'+stage:{'AUTHORED':stage} for stage in paths})
    monkeypatch.setattr(r.c,'fetch',lambda artifact,*args,**kwargs:paths[artifact['AUTHORED']])
    monkeypatch.setattr(r.c,'seal',lambda *_:None);monkeypatch.setattr(r.c,'publish',lambda report,*_:no_plaintext(report))
    result=r.collect({'legal_resource_amendment':{}},{})
    assert result['all_pass'] and result['branches']['legal']['failure_kind']=='TECHNICAL_FAIL'
    assert all(p['status']=='FAILED' and p['quality'] is None and p['quality_verdict'] is None for p in result['branches'].values())
    assert result['best_eligible_supplemental_arm'] is None and not result['eligible_above_0_372']
    assert not result['VAL_authorized'] and not result['held_opened']
    assert result['selection_FULL5_runs_and_continues_independently']
