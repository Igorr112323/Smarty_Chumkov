# SPDX-License-Identifier: MIT
"""Authored metadata/source strings only; no campaign model/corpus IO."""
from copy import deepcopy
from pathlib import Path
import pytest
from tools import v7_runtime_continuation as r
from tools import v7_wave2_recovery as recovery
from spanver.v7_inputs import digest


def signature(cap='AVX512'):
    return {'binding':{'source_inventory_sha256':'a'*64,'data_admission_sha256':'b'*64},
        'schedule':{'updates':7},'loss':{'gamma':0.},
        'runtime':{'CPU':{'model':'AUTHORED'},'torch_cpu_capability':cap,
            'torch_build':'AUTHORED static build\n  - CPU capability usage: '+cap+'\n  - COMMIT=AUTHORED\n',
            'machine':'x86_64','default_dtype':'torch.float32','deterministic':True,'deterministic_warn_only':False,
            'affinity_core_count':2,'threads':2,'interop_threads':1,'python':'AUTHORED-py','torch':'AUTHORED-2.6',
            'libc':['glibc','AUTHORED']}}


def transition():return {'schema':'v7-explicit-unchanged-pretrain-source-transition-v1',
    'parent_source_inventory_sha256':'a'*64,'child_source_inventory_sha256':'c'*64,
    'unchanged_fit_numerical_AST_sha256':'d'*64,'source_compatibility_proof_sha256':'e'*64}


def test_only_dynamic_corroborated_CPU_dispatch_line_is_normalized_not_compiler_or_versions():
    old=signature();new=signature('AVX2')
    assert r.static_torch_build(old['runtime'])==r.static_torch_build(new['runtime'])
    assert r.validate_transition(old,new)==['torch_build','torch_cpu_capability']
    bad=deepcopy(new);bad['runtime']['torch_build']+='DIFFERENT-COMPILER\n'
    with pytest.raises(ValueError,match='static torch build'):r.validate_transition(old,bad)
    bad=deepcopy(new);bad['runtime']['torch_cpu_capability']='AVX512'
    with pytest.raises(ValueError,match='must match'):r.validate_transition(old,bad)
    for field,value in [('python','DIFFERENT'),('torch','DIFFERENT'),('threads',4),('libc',['glibc','DIFFERENT'])]:
        bad=deepcopy(new);bad['runtime'][field]=value
        with pytest.raises(ValueError):r.validate_transition(old,bad)


def test_no_implicit_source_adaptation_and_no_data_loss_or_schedule_waiver():
    parent=signature();child=deepcopy(parent);child['binding']['source_inventory_sha256']='c'*64
    with pytest.raises(ValueError):r.validate_transition(parent,child)
    assert r.validate_transition(parent,child,transition())==[]
    for field in ('data_admission_sha256',):
        bad=deepcopy(child);bad['binding'][field]='f'*64
        with pytest.raises(ValueError):r.validate_transition(parent,bad,transition())
    for key in ('schedule','loss'):
        bad=deepcopy(child);bad[key]['AUTHORED-TAMPER']=1
        with pytest.raises(ValueError):r.validate_transition(parent,bad,transition())
    proof=transition();proof['child_source_inventory_sha256']='0'*64
    with pytest.raises(ValueError):r.validate_transition(parent,child,proof)


def old_module():
    return '''def source_inventory():
    return {"AUTHORED": "ORIGINAL"}
def fit(model, *, resume_from=None, progress=None):
    optimizer = ORIGINAL_UNCHANGED_OPTIMIZER(model)
    if resume_from is not None:
        parent_report=resume_from["fit_report"]
        if parent_report["binding"] != binding or parent_report["schedule"] != schedule:
            raise ValueError("AUTHORED strict binding")
        continuation=resume_runtime(engine, directory, expected_manifest_sha256=manifest,
                                    expected_parent_signature_sha256=signature)
        VERIFY_ORIGINAL_LEDGER()
    ORIGINAL_UNCHANGED_TRAIN_LOOP()
    ORIGINAL_UNCHANGED_SAVE_AND_REPORT()
'''


def new_module():
    text=old_module().replace('"ORIGINAL"','"CURRENT-INVENTORY-METADATA"')
    text=text.replace('progress=None):','progress=None, source_transition=None):')
    text=text.replace('parent_report["binding"] != binding or parent_report["schedule"] != schedule',
                      'parent_report["schedule"] != schedule')
    text=text.replace('        continuation=resume_runtime',
                      '        from tools.v7_runtime_continuation import validate_binding_transition\n'
                      '        validate_binding_transition(parent_report["binding"],binding,source_transition)\n'
                      '        continuation=resume_runtime')
    return text.replace('expected_parent_signature_sha256=signature)',
                        'expected_parent_signature_sha256=signature, source_transition=source_transition)')


def test_source_compatibility_masks_only_exact_admission_shim_not_training_or_resume_internals():
    a={'tools/v7_learning.py':'a'*64,'spanver/v7_fit_engine.py':'b'*64,'spanver/v7_goldstyle.py':'f'*64}
    b={**a,'tools/v7_learning.py':'c'*64,'spanver/v7_goldstyle.py':'d'*64}
    proof=recovery.compatibility_proof(a,b,old_module(),new_module())
    assert proof['parent_source_inventory_sha256']==digest(a)
    assert not proof['optimizer_scheduler_loss_labels_windows_or_schedule_changed']
    for before,after in [('ORIGINAL_UNCHANGED_TRAIN_LOOP','OTHER_LOOP'),
                         ('ORIGINAL_UNCHANGED_OPTIMIZER','NEW_OPTIMIZER'),
                         ('VERIFY_ORIGINAL_LEDGER','DO_NOT_VERIFY'),
                         ('ORIGINAL_UNCHANGED_SAVE_AND_REPORT','OTHER_SAVE')]:
        with pytest.raises(ValueError,match='numerical module/fit AST changed'):
            recovery.compatibility_proof(a,b,old_module(),new_module().replace(before,after))
    b['spanver/v7_fit_engine.py']='e'*64
    with pytest.raises(ValueError,match='numerical/input/recipe dependency changed'):
        recovery.compatibility_proof(a,b,old_module(),new_module())


def test_recovery_local_scope_refuses_before_API_or_any_campaign_IO(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    class Forbidden:
        def gh(self,*_):pytest.fail('local recovery reached network')
    with pytest.raises(ValueError,match='before any campaign IO'):
        recovery.ci_scope(Forbidden(),{})


@pytest.mark.parametrize('fault',[None,'old-source','not-finished','failure','rerun','duplicate','after-dispatch'])
def test_separate_full_dependency_code_gate_requires_exact_source_and_precedes_recovery(fault):
    run={'id':123,'head_branch':recovery.BRANCH,'head_sha':'a'*40,'display_title':'V7 learning / test / small-ce-001',
        'status':'completed','conclusion':'success','run_attempt':1,'event':'workflow_dispatch',
        'path':'.github/workflows/v7-pilot-log-diagnostic.yml','updated_at':'2026-12-03T10:00:00Z',
        'html_url':'https://github.com/Igorr112323/Smarty_Chumkov/actions/runs/123'}
    current={'head_sha':'a'*40,'created_at':'2026-12-03T10:01:00Z'}
    if fault=='old-source':run['head_sha']='b'*40
    elif fault=='not-finished':run['status']='in_progress'
    elif fault=='failure':run['conclusion']='failure'
    elif fault=='rerun':run['run_attempt']=2
    elif fault=='after-dispatch':run['updated_at']='2026-12-03T10:02:00Z'
    history={'total_count':1,'workflow_runs':[run]}
    if fault=='duplicate':history={'total_count':2,'workflow_runs':[run,deepcopy(run)]}
    if fault is None:assert recovery.source_matched_code_gate(history,current)['id']==123
    else:
        with pytest.raises(ValueError,match='BEFORE recovery dispatch'):recovery.source_matched_code_gate(history,current)


def test_original_archive_report_and_public_canonical_transport_need_content_not_reserialized_byte_equality():
    import json,hashlib
    original={'schema':'AUTHORED','ordered-first':{'z':1,'a':2.0},'ordered-last':True}
    raw=json.dumps(original,ensure_ascii=False,indent=2).encode()+b'\n'
    public=json.loads(json.dumps(original,sort_keys=True))
    public_bytes=(json.dumps(public,ensure_ascii=False,indent=2)+'\n').encode()
    assert hashlib.sha256(raw).digest()!=hashlib.sha256(public_bytes).digest()
    proof=recovery.verify_original_report_representation(raw,public)
    assert proof['typed_content_equal'] and proof['original_member_bytes_authenticated_by_exact_outer_archive_SHA']
    assert not proof['public_reserialization_byte_SHA_used_as_original_member_pin']
    for value in [3,True,1.0]:
        altered=deepcopy(public);altered['ordered-first']['z']=value
        with pytest.raises(ValueError,match='CONTENT differs'):recovery.verify_original_report_representation(raw,altered)
    with pytest.raises(ValueError,match='duplicate'):
        recovery.verify_original_report_representation(b'{"x":1,"x":1}',{'x':1})
