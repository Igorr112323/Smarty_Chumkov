"""Authored pseudo masks/distributions only. No corpus, teacher or network IO."""
from copy import deepcopy
import re
import pytest
from spanver import v7_self_training as p
from spanver import v7_common_schedule as slots
from spanver.v7_inputs import digest
from tools.data_quality import document_keys


def row(pid, answer='Верно 12 потом'):
    return {'pair_id': pid, 'split': 'train', 'document_text': 'AUTHORED document '+pid,
        'model_output': answer, 'doc_ids': ['AUTHORED-'+pid], 'spans': [], 'clean': True,
        'label_source': 'unlabeled', 'unlabeled_NOT_negative': True}


def scores(answer, values):
    return {'offsets': [list(m.span()) for m in re.finditer(r'\S+', answer)], 'probabilities': values}


def label(pid, positive=True):
    r = row(pid); s = scores(r['model_output'], [.01,.99,.01] if positive else [.01,.01,.01])
    result, reason = p.confidence_label(r, {t: deepcopy(s) for t in p.CONFIG['teachers']})
    assert reason == 'admitted'
    return result


def test_two_exact_saved_synthetic_only_teachers_agree_before_weighted_pseudo_target():
    child = label('a')
    assert child['spans'] == [{'start': 6, 'end': 7, 'text': '12', 'type': 'unsupported_addition'}]
    assert not child['clean'] and child['parent_pair_id'] == 'a'
    assert child['label_source'] == 'ensemble_pseudo_NOT_human_gold'
    assert .05 <= child['pseudo_label']['pair_weight'] <= .25
    assert child['pseudo_label']['teacher_gold_presentations'] == 0
    assert child['pseudo_label']['type_is_placeholder_NOT_inferred_semantic_error_type']


@pytest.mark.parametrize('mutation,reason', [('disagree','teacher_character_mask_disagreement'),('token','token_confidence'),('mean','mean_confidence')])
def test_thresholds_and_disagreement_are_hard_rejections_not_relaxed(mutation, reason):
    r = row('a'); s = scores(r['model_output'], [.01,.99,.01]); values={t:deepcopy(s) for t in p.CONFIG['teachers']}
    if mutation == 'disagree': values[p.CONFIG['teachers'][0]]['probabilities'][1] = .01
    elif mutation == 'token': values[p.CONFIG['teachers'][0]]['probabilities'][1] = .8
    else:
        for t in values: values[t]['probabilities'] = [.09,.91,.09]
    assert p.confidence_label(r, values) == (None, reason)


@pytest.mark.parametrize('mutation', ['missing_teacher','nan','gap','infinite','offset_order','gold'])
def test_no_missing_teacher_coverage_invalid_probabilities_or_gold_relabeling(mutation):
    r=row('a'); s=scores(r['model_output'],[.01,.99,.01]); values={t:deepcopy(s) for t in p.CONFIG['teachers']}
    t=p.CONFIG['teachers'][0]
    if mutation=='missing_teacher': values.pop(t)
    elif mutation=='nan': values[t]['probabilities'][1]=float('nan')
    elif mutation=='infinite': values[t]['probabilities'][1]=float('inf')
    elif mutation=='gap': values[t]['offsets'][1]=[7,8]
    elif mutation=='offset_order': values[t]['offsets'].reverse()
    else: r['label_source']='human_gold'
    with pytest.raises(ValueError): p.confidence_label(r, values)


def test_different_teacher_tokenization_can_agree_on_identical_nonwhite_characters():
    r=row('unicode','✅ 12 ещё')
    a=scores(r['model_output'],[.01,.99,.01])
    b={'offsets':[[0,1],[2,3],[3,4],[5,8]],'probabilities':[.01,.99,.99,.01]}
    child,reason=p.confidence_label(r,dict(zip(p.CONFIG['teachers'],[a,b])))
    assert reason=='admitted' and child['spans'][0]['text']=='12'


def test_opaque_and_all_gold_source_exclusion_happens_before_teachers():
    rows=[row('protected'),row('gold-doc'),row('allowed')]
    gold=[{**row('gold'), 'document_text':rows[1]['document_text'], 'doc_ids':rows[1]['doc_ids']}]
    fp={'roles':{'authored_held':{'pair_ids':['protected'],'document_keys':[]}}}
    kept,audit=p.isolate_unlabeled(rows,gold,fp)
    assert [r['pair_id'] for r in kept]==['allowed']
    assert audit['rejection_counts']=={'protected_or_original_gold_source':2}
    assert not audit['VAL_or_held_labels_opened'] and not audit['opaque_protected_isolation']['protected_texts_or_labels_opened']


def selected_fixture():
    candidates=[label('p'+str(i),i%2==0) for i in range(12)]
    fitting=[label('gold-a',True),label('gold-b',False)]
    cfg={**p.CONFIG,'minimum_selected_per_own_A':4,'minimum_selected_positive_and_clean_each':1,'maximum_selected_per_own_A':8}
    return candidates,fitting,cfg


def test_own_A_only_quotas_confidence_weights_no_padding_and_full_histogram_drift():
    candidates,fitting,cfg=selected_fixture(); selected,audit=p.select_packet(candidates,fitting,config=cfg)
    assert len(selected)==8 and audit['positive']==audit['clean']==4
    assert audit['span_length_comparison']['histogram_total_variation']==0
    assert audit['positive_prevalence_delta']==0 and audit['padding_or_duplicate_draws']==0
    assert not audit['confidence_or_drift_policy_fitted_on_C_T']
    again,_=p.select_packet(list(reversed(candidates)),fitting,config=cfg)
    assert selected==again
    with pytest.raises(ValueError,match='infeasible'):
        p.select_packet([r for r in candidates if r['clean']],fitting,config=cfg)
    with pytest.raises(ValueError,match='not enough'):
        p.select_packet(candidates,fitting,config={**cfg,'minimum_selected_per_own_A':50})


def test_pseudo_slots_keep_six_baseline_passes_and_actual_confidence_pair_weights():
    candidates,fitting,cfg=selected_fixture(); selected,_=p.select_packet(candidates,fitting,config=cfg)
    plan=p.slot_plan(['g'],['r'],selected,node_identity={'AUTHORED':True})
    assert plan['baseline_gold_presentations']==6 and plan['baseline_replay_presentations']==6
    assert plan['supplemental_presentations']==8 and plan['self_training_NOT_matched_to_legal_steps_or_draws']
    weights={r['pair_id']:r['pseudo_label']['pair_weight'] for r in selected}
    for slot in plan['slots']:
        if slot['role']=='supplemental': assert slot['weight']==weights[plan['mapping']['legal'][slot['pair_id']]]
    members={m['pair_id']:m['weight'] for m in plan['phases'][0]['members']}
    assert all(members[s['pair_id']]==s['weight'] for s in plan['slots'])


def test_production_config_does_not_allow_a_fixture_quota_or_favorable_confidence_change():
    assert p.validate_config(deepcopy(p.CONFIG))==digest(p.CONFIG)
    with pytest.raises(ValueError): p.validate_config({**p.CONFIG,'minimum_selected_per_own_A':2})
    with pytest.raises(ValueError): p.validate_config({**p.CONFIG,'minimum_token_confidence':.5})


def test_source_registration_corrects_small_metadata_only_draft_without_lowering_any_quota():
    from tools.v7_wave6_self import SOURCE
    assert len(SOURCE['files'])==2
    first,second=SOURCE['files']
    assert first['published_census_rows_NOT_new_admission']==1626 < p.CONFIG['minimum_isolated_unlabeled_pool']==2048
    assert second['transport']=='exact_original_git_LFS_target' and second['bytes']==53301312
    assert second['sha256']=='8acc11ff6de0d81172d3abf1b943ff651d314413ac5e9dcf18d03ca09b46c8c8'
    assert second['published_census_rows_NOT_new_admission'] is None
    assert p.CONFIG['minimum_selected_per_own_A']==512 and p.CONFIG['minimum_selected_positive_and_clean_each']==32
    assert not SOURCE['missing_target_source_substitution_or_quota_reduction']


def test_original_two_domain_payload_hashes_are_checked_before_any_parquet_parse_or_gold(tmp_path,monkeypatch):
    import pyarrow.parquet as pq
    from tools import v7_wave6_self as s,v7_learning as learning
    calls=[]
    def original(spec):
        calls.append(spec['domain'])
        if len(calls)==2:raise FileNotFoundError('AUTHORED-INCOMPLETE-LFS')
        return tmp_path/'not-opened.parquet'
    monkeypatch.setattr(s,'original_source',original)
    monkeypatch.setattr(pq,'read_table',lambda *_a,**_k:pytest.fail('partial original pool parsed'))
    monkeypatch.setattr(learning,'load_gold',lambda *_:pytest.fail('gold before complete source authentication'))
    with pytest.raises(FileNotFoundError,match='INCOMPLETE-LFS'):s.pool({'unlabeled_source':s.SOURCE})
    assert calls==['sberquad','ruscibench']


def test_exact_LFS_pointer_target_is_authenticated_without_wildcard_fetch_or_source_fallback(tmp_path,monkeypatch):
    import hashlib
    import subprocess
    from tools import v7_wave6_self as s
    payload=b'AUTHORED-ONLY-NOT-A-PARQUET';sha=hashlib.sha256(payload).hexdigest()
    pointer=f'version https://git-lfs.github.com/spec/v1\noid sha256:{sha}\nsize {len(payload)}\n'.encode()
    spec={'path':'AUTHORED/only-one.parquet','bytes':len(payload),'sha256':sha,
        'git_blob_sha1':hashlib.sha1(b'blob '+str(len(pointer)).encode()+b'\0'+pointer).hexdigest(),
        'transport':'exact_original_git_LFS_target'}
    monkeypatch.setenv('GITHUB_SHA','a'*40);monkeypatch.setattr(s.c,'ROOT',tmp_path)
    monkeypatch.setattr(s.c,'journal',lambda *_a,**_k:None)
    monkeypatch.setattr(subprocess,'check_output',lambda args,**_:pointer)
    commands=[]
    def fetch(args,**kw):
        commands.append(args)
        target=tmp_path/'.git/lfs/objects'/sha[:2]/sha[2:4]/sha
        target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(payload)
    monkeypatch.setattr(subprocess,'run',fetch)
    assert s.original_source(spec).read_bytes()==payload
    assert commands==[['git','lfs','fetch','origin','a'*40,'--include=AUTHORED/only-one.parquet','--exclude=']]
    bad={**spec,'git_blob_sha1':'0'*40}
    with pytest.raises(ValueError,match='pointer/OID/size'):s.original_source(bad)
    assert len(commands)==1
    target=tmp_path/'.git/lfs/objects'/sha[:2]/sha[2:4]/sha
    monkeypatch.setattr(subprocess,'run',lambda *_a,**_k:target.write_bytes(b'AUTHORED-TAMPER'))
    with pytest.raises(ValueError,match='full original'):s.original_source(spec)
