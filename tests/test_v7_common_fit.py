"""Actual tiny-random gradients, checkpoint/AdamW/RNG continuation; no real inputs."""
from copy import deepcopy
import pytest
import torch
from spanver import v7_common_schedule as slots
from spanver.v7_inputs import digest
from tools import v7_common_fit as f, v7_wave5_finish as audit
from v7_authored_training import plan as tiny_plan, deterministic_runtime
from test_v7_wave5_fit import tiny


def inputs():
    schedule=slots.slot_plan(['a','b'],['r'],{lane:['x','y'] for lane in slots.LANES},node_identity={'AUTHORED':True})
    encoded=lambda _pid:(tiny_plan(),torch.tensor([0,1,0,1,0]))
    return schedule,encoded,{'recipe':{'common_schedule':deepcopy(slots.CONFIG)},
        'upstream':{'files':{'tokenizer.json':{'sha256':'a'*64},'special_tokens_map.json':{'sha256':'b'*64}}},
        'inventory':{'AUTHORED':'c'*64},'input_identity':{'AUTHORED':True},
        'reference':slots.reference_class_weight(encoded,['a','b'],['r']),'rng_seed':812}


def test_real_tiny_fit_updates_all_layers_raw_journal_and_exact_six_gold_passes(tmp_path,deterministic_runtime):
    schedule,encoded,kw=inputs();torch.manual_seed(24);model=tiny(False)
    report=f.fit(model,encoded,schedule,{'name':'AUTHORED'},tmp_path/'fit',max_new_updates=100,**kw)
    assert report['complete_schedule'] and report['optimizer_updates']==3
    assert report['actual_completed_baseline_gold_passes']==6 and report['supplemental_presentations']==2
    assert report['committed_counts']['gold_pairs']==12 and report['committed_counts']['synthetic_pairs']==8
    assert all(v['before']!=v['after'] for v in report['encoder_and_head_probe_changes'].values())
    assert report['actual_LR_trace_sha256'] and not report['checkpoint_selection_on_gold_or_VAL']
    fitted,proof=audit.fit_journal(tmp_path)
    assert fitted==report and proof['commits']==3
    audit.checkpoint_files(tmp_path,report)


def test_same_host_tiny_sections_equal_uninterrupted_and_raw_link_has_no_extra_step(tmp_path,monkeypatch,deterministic_runtime):
    from tools import v7_runtime_continuation as continuation
    def same_host(parent,current,source_transition=None):
        assert parent==current and source_transition is None
        return []
    monkeypatch.setattr(continuation,'validate_transition',same_host)
    schedule,encoded,kw=inputs();torch.manual_seed(71);model=tiny(False);initial=deepcopy(model.state_dict())
    torch.manual_seed(92);full=f.fit(model,encoded,schedule,{'name':'AUTHORED'},tmp_path/'full/fit',max_new_updates=100,**kw)
    first=tiny(False);first.load_state_dict(initial);torch.manual_seed(92)
    prefix=f.fit(first,encoded,schedule,{'name':'AUTHORED'},tmp_path/'prefix/fit',max_new_updates=1,**kw)
    second=tiny(False);second.load_state_dict(initial)
    resumed=f.fit(second,encoded,schedule,{'name':'AUTHORED'},tmp_path/'resumed/fit',max_new_updates=100,resume_from={
        'fit_report':prefix,'consumed_path':tmp_path/'prefix/fit/consumed-ids.json',
        'lr_trace_path':tmp_path/'prefix/fit/actual-LR-trace.json','checkpoint_directory':tmp_path/'prefix/fit/checkpoint'},**kw)
    assert full['final_model_sha256']==resumed['final_model_sha256']
    assert full['committed_counts']==resumed['committed_counts']
    assert full['actual_LR_trace_sha256']==resumed['actual_LR_trace_sha256']
    assert full['binding']==resumed['binding']==prefix['binding']
    _,left=audit.fit_journal(tmp_path/'prefix');_,right=audit.fit_journal(tmp_path/'resumed')
    audit.link_journals(left,right,checkpoint=prefix['checkpoint'])
    assert right['start_update']==1 and right['last_update']==3


def test_supplemental_labels_or_changed_config_cannot_fit_class_weight(tmp_path,deterministic_runtime):
    schedule,encoded,kw=inputs();model=tiny(False)
    kw['reference']={**kw['reference'],'supplemental_labels_used':True}
    with pytest.raises(ValueError,match='baseline-only'):f.fit(model,encoded,schedule,{},tmp_path/'refused',**kw)
    assert not (tmp_path/'refused').exists()


def test_real_pinned_two_core_driver_uses_unchanged_runtime_reader_without_a_test_waiver(tmp_path):
    import os
    from pathlib import Path
    import subprocess
    import sys
    root=Path(__file__).resolve().parent.parent
    script=r'''
import sys
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/'tests'))
from copy import deepcopy
import torch
from test_v7_common_fit import inputs
from test_v7_wave5_fit import tiny
from tools import v7_common_fit as fit,v7_wave5_finish as audit
from tools.v7_engineering_pilot import configure_cpu
configure_cpu({'cpu_cores':2,'torch_threads':2,'interop_threads':1,'seed':20261203})
base=Path(sys.argv[1]);schedule,encoded,kw=inputs()
torch.manual_seed(71);model=tiny(False);initial=deepcopy(model.state_dict())
torch.manual_seed(92);whole=fit.fit(model,encoded,schedule,{'name':'AUTHORED'},base/'whole/fit',max_new_updates=100,**kw)
first=tiny(False);first.load_state_dict(initial);torch.manual_seed(92)
prefix=fit.fit(first,encoded,schedule,{'name':'AUTHORED'},base/'prefix/fit',max_new_updates=1,**kw)
second=tiny(False);second.load_state_dict(initial)
resumed=fit.fit(second,encoded,schedule,{'name':'AUTHORED'},base/'resumed/fit',max_new_updates=100,resume_from={
 'fit_report':prefix,'consumed_path':base/'prefix/fit/consumed-ids.json','lr_trace_path':base/'prefix/fit/actual-LR-trace.json',
 'checkpoint_directory':base/'prefix/fit/checkpoint'},**kw)
assert resumed['final_model_sha256']==whole['final_model_sha256']
assert resumed['actual_LR_trace_sha256']==whole['actual_LR_trace_sha256']
assert resumed['cross_job_continuations'][-1]['handoff_has_no_optimizer_step']
audit.checkpoint_files(base/'resumed',resumed)
_,left=audit.fit_journal(base/'prefix');_,right=audit.fit_journal(base/'resumed')
audit.link_journals(left,right,checkpoint=prefix['checkpoint'])
print('UNMODIFIED_READER_TINY_PASS')
'''
    env={**os.environ,'TORCHINDUCTOR_COMPILE_THREADS':'1','SPANVER_V7_CYCLE':'small-ce-001','HF_HUB_OFFLINE':'1','TRANSFORMERS_OFFLINE':'1'}
    result=subprocess.run([sys.executable,'-c',script,str(tmp_path)],env=env,cwd=root,text=True,capture_output=True,timeout=60)
    assert result.returncode==0,result.stderr
    assert result.stdout.strip()=='UNMODIFIED_READER_TINY_PASS'
