# SPDX-License-Identifier: MIT
"""Invented source strings and commit events only; no campaign/model IO."""
import ast
from copy import deepcopy
import json
from pathlib import Path

import pytest
import yaml

from spanver.v7_inputs import digest
from tools import v7_wave5_finish as finish
from tools import v7_wave5_missing_augmentation as aug
from test_v7_wave5_augmentation import parent, children


def journal(start=834, count=4, previous='a'*64):
    rows = []
    for update in range(start+1,start+count+1):
        row = {'phase':'batch_committed','completed_batch':update-1,'parent_history_sha256':previous,
               'committed_counts':{'optimizer_updates':update},'increments':{'optimizer_updates':1}}
        previous = digest(row); rows.append({**row,'history_sha256':previous,'created_utc':'AUTHORED'})
    return b'\n'.join(json.dumps(r).encode() for r in rows)+b'\n'


def test_actual_journal_cannot_be_replaced_by_declared_schedule_or_job_success():
    proof = finish.commits(journal(),start=834)
    assert proof['last_update']==838 and proof['commits']==4
    assert proof['first']['committed_counts']['optimizer_updates']==835
    with pytest.raises(ValueError):finish.commits(b'{"phase":"success","scheduled_updates":5004}\n',start=834)
    with pytest.raises(ValueError):finish.commits(journal(),start=0)
    with pytest.raises(ValueError,match='duplicate'):
        finish.commits(b'{"phase":"batch_committed","phase":"batch_committed"}\n',start=834)


@pytest.mark.parametrize('change',['digest','skip','increment','parent'])
def test_tampered_training_journal_rejected(change):
    rows=[json.loads(line) for line in journal().splitlines()]
    if change=='digest':rows[1]['committed_counts']['optimizer_updates']=1000
    if change=='skip':rows.pop(1)
    if change=='increment':rows[1]['increments']['optimizer_updates']=0
    if change=='parent':rows[1]['parent_history_sha256']='b'*64
    with pytest.raises(ValueError):finish.commits(b'\n'.join(json.dumps(r).encode() for r in rows),start=834)


def test_truncated_canceled_final_write_does_not_invent_optimizer_commit():
    assert finish.commits(journal()+b'{"phase":"batch_com',start=834)['last_update']==838
    with pytest.raises(json.JSONDecodeError):finish.commits(journal()+b'{broken}\n',start=834)


def test_cached_three_descendants_are_never_regenerated_or_replaced():
    p=parent(); old=children([p]); saved=aug.retained_by_parent([p],old)
    result,calls=aug.complete_parent(p,saved[p['pair_id']],lambda text:pytest.fail('completed source parent regenerated'))
    assert result==old and calls==0
    changed=deepcopy(old);changed[0]['model_output']+='!'
    with pytest.raises(ValueError,match='cache'):aug.retained_by_parent([p],changed)


def test_missing_variants_only_are_filled_with_actual_nonidentity_rewrites():
    p=parent(); old=children([p])[:1]
    def rewrite(text):
        return [text.replace('дан','приведён'),text.replace('дан','представлен'),text.replace('дан','изложен')]
    result,calls=aug.complete_parent(p,old,rewrite)
    assert len(result)==3 and calls>0 and result[0]==old[0]
    audit=aug.g.audit_collection([p],result)
    assert audit['span_style_comparison']['histogram_total_variation']==0
    assert not audit['human_sample_review_completed']
    assert {r['augmentation']['variant'] for r in result}=={0,1,2}


def test_no_shrink_or_identity_padding_when_paraphrases_still_missing():
    p=parent(); old=children([p])[:1]
    result,_=aug.complete_parent(p,old,lambda text:[text])
    assert result==old
    with pytest.raises(ValueError,match='EVERY parent'):aug.g.audit_collection([p],result)


def test_exact_source_substrings_and_no_protected_answer_edit():
    p=parent();result,_=aug.complete_parent(p,[],lambda text:[text.replace('дан','приведён'),text.replace('дан','изложен'),text.replace('дан','представлен')])
    assert len(result)==3
    for child in result:
        assert child['spans']==p['spans']
        for edit in child['augmentation']['document_edits']:
            assert p['document_text'][edit['start']:edit['end']]==edit['before']
    assert all(0<=a<b<=len(p['document_text']) for a,b in aug.units(p['document_text']))


def test_missing_only_workflow_has_no_completed_training_replay_or_VAL():
    jobs=yaml.safe_load(Path('.github/workflows/v7-wave5-finish.yml').read_text())['jobs']
    assert jobs['paraphrase_missing']['strategy']['max-parallel']==8
    assert jobs['paired_prefix']['strategy']['matrix']['lane']==['aug','repeat']
    assert jobs['paired_finish']['strategy']['max-parallel']==8
    assert jobs['paired_meta']['strategy']['max-parallel']==10
    assert jobs['endpoint_collect']['if'].startswith('always()')
    assert "needs.paired_prefix.result == 'failure'" in jobs['paired_finish']['if']
    assert "needs.paired_finish.result == 'failure'" in jobs['paired_meta']['if']
    assert not any('base_shared' in k or k=='historical' or k=='val' for k in jobs)
    commands='\n'.join(s.get('run','') for j in jobs.values() for s in j['steps'])
    assert '--stage base-pretrain' not in commands and '--lane boundary' not in commands
    assert 'val-fold' not in commands and 'val-collect' not in commands
    tree=ast.parse(Path('tools/v7_wave5_finish.py').read_text())
    finalize=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='finalize_endpoint_fold')
    assert not any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr in {'fit','fit_meta'} for n in ast.walk(finalize))
    assert 'actual-meta-fit.json' in ast.unparse(finalize)


def test_finish_registration_preserves_frozen_numerics_and_forbids_base_rollback():
    import hashlib
    p=json.loads(Path(finish.REGISTRATION).read_text())
    assert p['parent_run_id']==finish.PARENT and p['parent_sha']==finish.PARENT_SHA
    assert not p['base_rollback_authorized'] and not p['VAL_authorized']
    assert p['new_gold_training_lanes']==['aug','repeat']
    for name,expected in p['files_sha256'].items():
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==expected,name


def test_cross_section_history_cannot_skip_a_committed_suffix():
    left=finish.commits(journal(start=0,count=4),start=0)
    right=finish.commits(journal(start=4,count=3,previous=left['last']['history_sha256']),start=4)
    finish.link_journals(left,right)
    with pytest.raises(ValueError):finish.link_journals(left,finish.commits(journal(start=4,count=3),start=4))
    bad=deepcopy(right);bad['first']['committed_counts']['optimizer_updates']+=1
    with pytest.raises(ValueError):finish.link_journals(left,bad)


def test_failure_receipt_has_only_repository_frames_and_known_constants(tmp_path):
    path=tmp_path/'failure';path.mkdir()
    (path/'traceback.txt').write_text('Traceback (most recent call last):\n'
        '  File "/private/location/spanver/v7_system_fusion.py", line 51, in endpoint_features\n'
        '    raise ValueError(PROTECTED_AUTHOR_TEXT)\nValueError: PROTECTED_AUTHOR_TEXT\n')
    proof=finish.trace_receipt(tmp_path)
    assert proof['source_frames']==[{'source':'spanver/v7_system_fusion.py','line':51,'function':'endpoint_features'}]
    assert proof['known_source_constant'] is None
    assert 'PROTECTED_AUTHOR_TEXT' not in json.dumps(proof) and '/private/location' not in json.dumps(proof)
    from tools.auto_v6_evidence import no_plaintext
    no_plaintext(proof)


def test_existing_meta_witness_must_bind_exact_unchanged_matrix_and_head(tmp_path):
    from tools.protocol_common import sha256,write_json
    write_json(tmp_path/'head.json',{'variant':'start-end','iterations_completed':240})
    (tmp_path/'A-inner-matrix.npz').write_bytes(b'AUTHORED MATRIX')
    witness={'phase':'actual_meta_fit_completed','iterations_completed':240,'C_or_T_used_for_fit':False,
        'head_sha256':sha256(tmp_path/'head.json'),'matrix_sha256':sha256(tmp_path/'A-inner-matrix.npz')}
    write_json(tmp_path/'actual-meta-fit.json',witness)
    registration={'existing_meta_fits':{'start-end':{'4':witness}}}
    assert finish.verify_meta(tmp_path,variant='start-end',outer=4,registration=registration)[0]==witness
    (tmp_path/'A-inner-matrix.npz').write_bytes(b'CHANGED AUTHORED MATRIX')
    with pytest.raises(ValueError,match='no replacement meta fit'):
        finish.verify_meta(tmp_path,variant='start-end',outer=4,registration=registration)


def test_endpoint_completion_reuses_saved_actual_head_without_any_refit(tmp_path,monkeypatch):
    import numpy as np
    from test_v7_wave5 import fixture
    from test_v7_wave2 import records_fixture,scores
    from tools.protocol_common import write_json,sha256
    from spanver import v7_system_fusion as fusion
    from tools import v7_wave5 as w
    fitting,views,system=fixture('start-end')
    # This is a small authored estimator made ONLY for this test. The campaign
    # finalize path below is then forbidden from calling any fitting function.
    head,matrix=fusion.fit_meta(fitting,views,system,'start-end')
    rows,chain,_=records_fixture();by_id={r['pair_id']:r for r in rows}
    node=chain['refit_A'];refit={'node':node,'fit_gold_ids':{k:node['fit_gold_ids'] for k in ('encoder','lexical','idf')},
        'shared_pretrain_gold_labels_used':False,'scores':{'encoder':{}},'native_lexical':{}}
    for pid in node['predict_ids']:
        score,native=scores(by_id[pid]);refit['native_lexical'][pid]=native
        refit['scores']['encoder'][pid]={'offsets':score['offsets'],'start_probabilities':score['probabilities'],
            'end_probabilities':list(reversed(score['probabilities']))}
    records={f'inner-{i}':r for i,r in enumerate(views['boundary'])};records['refit-A']=refit
    saved=tmp_path/'saved';saved.mkdir();write_json(saved/'head.json',head)
    np.savez_compressed(saved/'A-inner-matrix.npz',**matrix)
    witness={'phase':'actual_meta_fit_completed','iterations_completed':240,'C_or_T_used_for_fit':False,
        'head_sha256':sha256(saved/'head.json'),'matrix_sha256':sha256(saved/'A-inner-matrix.npz')}
    write_json(saved/'actual-meta-fit.json',witness)
    controls=tmp_path/'controls';controls.mkdir()
    write_json(controls/'fold-result.json',{'outer_fold':4,'lane':'gold-e6-tv0','all_pass':True,
        'provenance':{'run_id':str(w.old.BUDGET_RUN),'sha':w.SOURCE_SHAS[w.old.BUDGET_RUN]}})
    write_json(controls/'T-predictions.json',{name:{pid:[] for pid in chain['outer_target_ids']} for name in w.old.CONTROLS.values()})
    monkeypatch.setattr(w,'OUT',tmp_path/'out')
    monkeypatch.setattr(w,'ci_scope',lambda:{'existing_meta_fits':{'start-end':{'4':witness}}})
    monkeypatch.setattr(w,'plan_source',lambda:{'historical_GBM_reference':{'AUTHORED':True}})
    monkeypatch.setattr(w.l,'load_gold',lambda *a:(rows,{}))
    monkeypatch.setattr(finish,'nested_graph',lambda gold:{'chains':[None]*4+[chain]})
    monkeypatch.setattr(finish,'download',lambda name,*a,**k:saved if name=='v7-wave5-start-end-outer-4' else controls)
    monkeypatch.setattr(w,'load_records',lambda *a:records)
    monkeypatch.setattr(w,'public',lambda *a:None)
    monkeypatch.setattr(fusion,'fit_meta',lambda *a,**k:pytest.fail('completed meta head was refitted'))
    monkeypatch.setattr(w,'base',lambda *a,**k:pytest.fail('completed encoder was refitted'))
    finish.finalize_endpoint_fold()
    result=json.loads((w.OUT/'folds/start-end/4/fold-result.json').read_text())
    assert result['new_meta_fits']==0 and result['new_encoder_or_lexical_or_IDF_fits']==0
    assert result['actual_meta_fit']==witness and result['existing_meta_fit_source_run']==finish.PARENT
    assert sha256(w.OUT/'folds/start-end/4/head.json')==witness['head_sha256']
    assert not result['VAL_opened'] and not result['held_opened']


def authored_cpu_bridge(changed=True):
    left=finish.commits(journal(start=0,count=4),start=0)
    checkpoint={'manifest_sha256':'b'*64,'manifest':{'signature_sha256':'c'*64,
        'history_sha256':left['last']['history_sha256'],'next_batch':4,'committed_counts':left['last']['committed_counts']}}
    handoff={'schema':'v7-explicit-stateful-runtime-handoff-v1','parent_manifest_sha256':checkpoint['manifest_sha256'],
        'parent_signature_sha256':'c'*64,'child_signature_sha256':'d'*64 if changed else 'c'*64,
        'parent_history_sha256':left['last']['history_sha256'],'restored_next_batch':4,
        'handoff_has_no_optimizer_step':True,'all_numerical_state_unchanged':True,
        'stateful_continuation_NOT_optimizer_restart':True,'explicit_source_only_transition':None,
        'changed_runtime_fields':['CPU'] if changed else [],'numerical_state_sha256_before_and_after':'e'*64}
    handoff['child_history_sha256']=digest(['v7-explicit-stateful-runtime-handoff-v1',checkpoint['manifest_sha256'],
        handoff['parent_history_sha256'],handoff['child_signature_sha256'],4]) if changed else handoff['parent_history_sha256']
    return left,checkpoint,handoff


@pytest.mark.parametrize('changed',[False,True])
def test_accepted_frozen_no_step_runtime_handoff_is_not_a_broken_optimizer_history(changed):
    left,checkpoint,handoff=authored_cpu_bridge(changed)
    raw=json.dumps({'created_utc':'AUTHORED','phase':'cross_job_resumed_committed_state',**handoff}).encode()+b'\n'
    raw+=journal(start=4,count=3,previous=handoff['child_history_sha256'])
    right=finish.commits(raw,start=4)
    assert right['commits']==3 and right['last_update']==7 and right['handoffs']==[handoff]
    finish.link_journals(left,right,checkpoint=checkpoint)
    with pytest.raises(ValueError,match='authenticated parent checkpoint'):
        finish.link_journals(left,right)
    # Same-runtime or explicit CPU rekey, NEVER an optimizer restart/replay.
    assert right['first']['committed_counts']['optimizer_updates']==5


@pytest.mark.parametrize('fault',['manifest','parent_signature','cursor','parent_history','child_history',
    'numeric_state','optimizer_step','restart','threads','source_change','no_zero_copy_proof'])
def test_cpu_history_bridge_cannot_waive_checkpoint_state_schedule_or_replay_guards(fault):
    left,checkpoint,handoff=authored_cpu_bridge()
    if fault=='manifest':handoff['parent_manifest_sha256']='0'*64
    elif fault=='parent_signature':handoff['parent_signature_sha256']='0'*64
    elif fault=='cursor':handoff['restored_next_batch']=3
    elif fault=='parent_history':handoff['parent_history_sha256']='0'*64
    elif fault=='child_history':handoff['child_history_sha256']='0'*64
    elif fault=='numeric_state':handoff['numerical_state_sha256_before_and_after']='not-an-authenticated-sha'
    elif fault=='optimizer_step':handoff['handoff_has_no_optimizer_step']=False
    elif fault=='restart':handoff['stateful_continuation_NOT_optimizer_restart']=False
    elif fault=='threads':handoff['changed_runtime_fields']=['threads']
    elif fault=='source_change':handoff['explicit_source_only_transition']={'invented_waiver':True}
    else:handoff['all_numerical_state_unchanged']=False
    raw=json.dumps({'phase':'cross_job_resumed_committed_state',**handoff}).encode()+b'\n'
    raw+=journal(start=4,count=3,previous=handoff['child_history_sha256'])
    with pytest.raises(ValueError):finish.link_journals(left,finish.commits(raw,start=4),checkpoint=checkpoint)


@pytest.mark.parametrize('kind',['transport','filesystem','safety'])
def test_telemetry_failure_cannot_discard_committed_work_or_swallow_safety_errors(tmp_path,monkeypatch,kind):
    import subprocess
    from tools.protocol_common import write_json
    from tools import v7_wave5 as w
    monkeypatch.setattr(w,'OUT',tmp_path)
    write_json(tmp_path/'public/authored.json',{'schema':'AUTHORED-AGGREGATE','committed_updates':7})
    error=(subprocess.CalledProcessError(1,['AUTHORED-NO-EXTERNAL-COMMAND']) if kind=='transport' else
           OSError('AUTHORED PRIVATE ERROR') if kind=='filesystem' else ValueError('AUTHORED SAFETY REFUSAL'))
    def broken(*a,**k):raise error
    monkeypatch.setattr(finish,'ORIGINAL_PUBLIC',broken)
    if kind=='safety':
        with pytest.raises(ValueError,match='SAFETY'):finish.public({},'authored')
        assert not (tmp_path/'telemetry-failures/authored.json').exists()
    else:
        finish.public({},'authored')
        report=json.loads((tmp_path/'telemetry-failures/authored.json').read_text())
        assert report['transport_failure_not_training_failure'] and not report['replay_authorized']
        assert report['report_sha256'] and 'PRIVATE ERROR' not in json.dumps(report)
