"""Authored metadata/tensors only, never CI source artifact/model/corpus access."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zlib
import pytest
from tools import v7_integrity as m, v7_quantization_diagnostic as q


def ci(monkeypatch, stage="fixtures"):
    for key, value in {"GITHUB_ACTIONS": "true", "GITHUB_REPOSITORY": m.REPOSITORY,
        "GITHUB_REF": "refs/heads/" + m.BRANCH, "GITHUB_EVENT_NAME": "workflow_dispatch", "GITHUB_RUN_ATTEMPT": "1",
        "GITHUB_RUN_ID": "100", "GITHUB_SHA": "a"*40, "SPANVER_SOURCE_SHA": "a"*40,
        "SPANVER_V7_INTEGRITY_STAGE": stage}.items(): monkeypatch.setenv(key, value)
    monkeypatch.delenv("SPANVER_ACCEPTANCE", raising=False)


def report(failed=False):
    return {"schema": m.SCHEMAS["fixtures"], "provenance": {"run_id": "100", "run_attempt": "1", "sha": "a"*40},
            "tests": 2, "failures": int(failed), "errors": 0, "skipped": 0, "all_pass": not failed,
            **{k: False for k in ("corpora_opened", "pretrained_models_opened", "task_training_performed", "task_quality_measured",
                "VAL_or_held_opened", "contract_speed_gate_measured", "runtime_promoted", "pilot_weights_used_for_task")}}


def test_fixed_scope_source_inventory_and_terminal_parent_plan_are_not_repinned():
    p = m.load_plan()
    assert all(p[k] is False for k in m.DENIED)
    assert p["parent_plan_sha256"] == m.PARENT_PLAN_SHA
    assert len(m.PIN_FILES) == len(set(m.PIN_FILES))
    assert m.sha256(m.ROOT / 'data/v7_engineering_pilot_002_plan.json') == m.PARENT_PLAN_SHA
    # Pure mechanical library cannot load a registry, corpus, tokenizer or model.
    tree = ast.parse((m.ROOT / 'spanver/v7_streaming_mil.py').read_text())
    modules = {n.module for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
    assert not any(n and n.startswith(('tools', 'transformers', 'huggingface_hub')) for n in modules)
    assert not any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in {'open', 'eval', 'exec'} for n in ast.walk(tree))


def test_source_tamper_fails_before_any_artifact(monkeypatch):
    monkeypatch.setattr(m, 'sha256', lambda _: '0'*64)
    with pytest.raises(ValueError, match='source pin'): m.load_plan()


@pytest.mark.parametrize('key,value', [
    ('GITHUB_ACTIONS','false'), ('GITHUB_EVENT_NAME','push'), ('GITHUB_EVENT_NAME','pull_request'),
    ('GITHUB_EVENT_NAME','schedule'), ('GITHUB_RUN_ATTEMPT','2'), ('GITHUB_REF','refs/heads/main'),
    ('SPANVER_SOURCE_SHA','b'*40), ('SPANVER_ACCEPTANCE','1'), ('SPANVER_V7_INTEGRITY_STAGE','pilot'),
])
def test_local_legacy_push_pr_retry_other_branch_and_acceptance_are_denied(monkeypatch, key, value):
    ci(monkeypatch); m.context('fixtures'); monkeypatch.setenv(key,value)
    with pytest.raises(ValueError): m.context('fixtures')


def test_controller_stage_isolation_no_task_or_legacy_entry():
    import yaml
    workflow = yaml.load((m.ROOT / m.WORKFLOW).read_text(), Loader=yaml.BaseLoader)
    assert set(workflow['on']) == {'workflow_dispatch'}
    assert workflow['on']['workflow_dispatch']['inputs']['stage']['options'] == ['fixtures','quantization']
    assert workflow['permissions'] == {'contents':'read','actions':'read','issues':'write'}
    assert set(workflow['jobs']) == {'fixtures','quantization'}
    assert workflow['jobs']['quantization']['if'] == "inputs.stage == 'quantization'"
    assert workflow['jobs']['quantization']['needs'] == 'fixtures'
    assert workflow['jobs']['quantization']['strategy']['fail-fast'] == 'false'
    assert workflow['jobs']['fixtures']['env']['SPANVER_V7_INTEGRITY_STAGE'] == 'fixtures'


def dispatch_api(count=1):
    current={'id':100,'head_sha':'a'*40,'path':m.WORKFLOW,'event':'workflow_dispatch','run_attempt':1,
             'head_branch':m.BRANCH,'display_title':'V7 integrity / quantization / '+m.REGISTRATION}
    historical=[{**current,'id':50,'display_title':'V7 corpus-free engineering / pilot / v7-pilot-002'},
                {**current,'id':51,'display_title':'V7 authored window mechanics / v7-window-mechanics-001'},
                {**current,'id':52,'display_title':'V7 integrity / fixtures / '+m.REGISTRATION}]
    def api(path):
        if path == 'actions/runs/100': return current
        if path.startswith('actions/workflows/'): return {'total_count':len(historical)+count,'workflow_runs':historical+[current]*count}
        raise AssertionError('unexpected API request')
    return api


def test_sole_dispatch_counts_only_exact_new_numerical_scope_and_rejects_repetition(tmp_path, monkeypatch):
    ci(monkeypatch,'quantization')
    (tmp_path / m.PLAN).parent.mkdir(); (tmp_path / m.PLAN).write_text('{}')
    monkeypatch.setenv('SPANVER_V7_INTEGRITY_PLAN_SHA256',m.sha256(tmp_path / m.PLAN))
    m.sole_dispatch({},root=tmp_path,api=dispatch_api())
    for count in (0,2):
        with pytest.raises(ValueError,match='one source-bound'): m.sole_dispatch({},root=tmp_path,api=dispatch_api(count))
    (tmp_path/'data/v7_integrity_quantization_receipt.json').write_text('{}')
    with pytest.raises(ValueError,match='one source-bound'): m.sole_dispatch({},root=tmp_path,api=dispatch_api())


def parent_api(*, patch_run=None, patch_artifact=None):
    spec=m.PARENT_ARTIFACTS['small']
    run={'id':m.PARENT_RUN,'head_sha':m.PARENT_HEAD,'status':'completed','conclusion':'success','path':m.WORKFLOW,
         'event':'workflow_dispatch','run_attempt':1,'head_branch':m.BRANCH,**(patch_run or {})}
    artifact={**spec,'expired':False,'workflow_run':{'id':m.PARENT_RUN,'head_sha':m.PARENT_HEAD},**(patch_artifact or {})}
    def api(path):
        if path == f'actions/runs/{m.PARENT_RUN}': return run
        if path == f"actions/artifacts/{spec['id']}": return artifact
        raise AssertionError('only exact corpus-free artifact permitted')
    return api


def test_exact_parent_identity_is_authenticated_not_latest_artifact():
    assert q.verify_parent('small',api=parent_api())['id'] == m.PARENT_ARTIFACTS['small']['id']
    for patch in ({'head_sha':'b'*40},{'conclusion':'failure'},{'run_attempt':2},{'event':'push'}):
        with pytest.raises(ValueError): q.verify_parent('small',api=parent_api(patch_run=patch))
    for patch in ({'digest':'sha256:'+'0'*64},{'expired':True},{'id':42},{'size_in_bytes':1}):
        with pytest.raises(ValueError): q.verify_parent('small',api=parent_api(patch_artifact=patch))


def test_consumed_graph_and_config_hashes_are_verified_before_any_native_loading(tmp_path):
    files={}; specs={}
    for name in ('token-classifier.fp32.onnx','token-classifier.dynamic-int8.onnx','config.json'):
        path=tmp_path/name; raw=('authored dummy '+name).encode(); path.write_bytes(raw)
        files[name]=path; specs[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    parent={'export':{'files':specs}}
    assert q.source_files(tmp_path,parent) == files
    files['config.json'].write_text('different')
    with pytest.raises(ValueError,match='bytes differ'): q.source_files(tmp_path,parent)


def test_early_authentication_failure_is_negative_before_any_model_or_array_execution(tmp_path, monkeypatch):
    ci(monkeypatch,'quantization'); monkeypatch.setattr(q,'ROOT',tmp_path)
    monkeypatch.setattr(m,'load_plan',lambda: {'recipe':m.RECIPE})
    monkeypatch.setattr(m,'sole_dispatch',lambda _: None)
    monkeypatch.setattr(q,'install_io_guard',lambda: None)
    def fail(_): raise ValueError('authored source authentication failure')
    monkeypatch.setattr(q,'verify_parent',fail)
    actual=q.execute('small')
    assert not actual['all_pass'] and not actual['execution_complete']
    assert actual['failure']['phase'] == 'authenticate one already-completed corpus-free artifact'
    assert 'variants' not in actual
    assert json.loads((tmp_path/m.OUT/'small/report.json').read_text()) == actual


def test_existing_slot_is_not_overwritten_or_reexecuted(tmp_path, monkeypatch):
    ci(monkeypatch,'quantization'); monkeypatch.setattr(q,'ROOT',tmp_path)
    monkeypatch.setattr(m,'load_plan',lambda: {'recipe':m.RECIPE}); monkeypatch.setattr(m,'sole_dispatch',lambda _: None)
    path=tmp_path/m.OUT/'small/report.json'; path.parent.mkdir(parents=True); path.write_bytes(b'authored immutable previous report')
    with pytest.raises(ValueError,match='fresh slot required'): q.execute('small')
    assert path.read_bytes() == b'authored immutable previous report'


def test_partitioned_discrepancy_does_not_mislabel_context_or_padding_as_active_answer():
    import numpy as np
    floating=np.array([[[0.,0.],[2.,-2.],[0.,0.],[0.,0.]]],dtype=np.float32)
    quantized=floating.copy(); quantized[0,0]=[0.,4.]; quantized[0,3]=[4.,-4.]
    labels=np.array([[-100,1,-100,-100]]); mask=np.array([[1,1,1,0]])
    r=q.discrepancies(floating,quantized,labels,mask)
    assert r['active_answer']['positions'] == 1 and r['active_answer']['max_abs_probability_delta'] == 0.
    assert r['context_or_special']['positions'] == 2 and r['padding']['positions'] == 1
    assert r['padding']['max_abs_probability_delta'] > .49
    quantized[0,1]=[-2.,2.]
    r=q.discrepancies(floating,quantized,labels,mask)
    assert r['active_answer']['max_abs_probability_delta'] > .9
    assert r['active_answer']['binary_argmax_disagreements_NOT_accuracy'] == 1
    r=q.discrepancies(floating[:,:3],quantized[:,:3],labels[:,:3],mask[:,:3])
    assert r['padding']['positions'] == 0 and r['padding']['max_abs_probability_delta'] is None


@pytest.mark.parametrize('kind',['nan','shape','labels','padding'])
def test_bad_discrepancy_payloads_fail_not_clip_or_hide_strata(kind):
    import numpy as np
    x=np.zeros((1,2,2)); y=x.copy(); labels=np.array([[1,-100]]); mask=np.array([[1,0]])
    if kind == 'nan': y[0,0,0]=np.nan
    elif kind == 'shape': y=y[:,:1]
    elif kind == 'labels': labels[0,0]=2
    else: mask[0,0]=0
    with pytest.raises(ValueError): q.discrepancies(x,y,labels,mask)


def test_python_open_guard_blocks_authored_fake_corpus_and_other_output_in_child(tmp_path):
    fake=tmp_path/'fake'; (fake/'Dataset').mkdir(parents=True); (fake/'out/other').mkdir(parents=True)
    (fake/'Dataset/example.json').write_text('{}'); (fake/'out/other/model.onnx').write_bytes(b'authored dummy')
    code='''
from pathlib import Path
from tools.v7_quantization_diagnostic import install_io_guard
root=Path(%r)
install_io_guard(root=root)
for name in ('Dataset/example.json','out/other/model.onnx'):
    try: (root/name).read_bytes()
    except PermissionError: pass
    else: raise AssertionError('fake corpus/other model was not blocked')
print('authored child guard PASS')
''' % str(fake)
    result=subprocess.run([sys.executable,'-c',code],text=True,capture_output=True)
    assert result.returncode == 0,result.stderr


@pytest.mark.parametrize('unsigned,reduce_range',[(False,True),(True,False)])
def test_tiny_authored_matmul_exercises_the_exact_two_ORT_quantization_APIs(tmp_path, unsigned, reduce_range):
    import numpy as np
    import onnx
    import onnxruntime as ort
    from onnxruntime.quantization import QuantType, quantize_dynamic
    weights=np.linspace(-.5,.5,32,dtype=np.float32).reshape(16,2)
    graph=onnx.helper.make_graph([onnx.helper.make_node('MatMul',['x','weights'],['y'])], 'authored-only',
        [onnx.helper.make_tensor_value_info('x',onnx.TensorProto.FLOAT,[None,16])],
        [onnx.helper.make_tensor_value_info('y',onnx.TensorProto.FLOAT,[None,2])],
        [onnx.numpy_helper.from_array(weights,'weights')])
    model=onnx.helper.make_model(graph,opset_imports=[onnx.helper.make_opsetid('',17)])
    source=tmp_path/'authored.onnx'; target=tmp_path/'authored-int8.onnx'; onnx.save(model,str(source))
    quantize_dynamic(str(source),str(target),weight_type=QuantType.QUInt8 if unsigned else QuantType.QInt8,
        reduce_range=reduce_range,per_channel=True,op_types_to_quantize=['MatMul'],use_external_data_format=False)
    converted=onnx.load(str(target))
    assert any(n.op_type == 'MatMulInteger' for n in converted.graph.node)
    assert any(t.data_type == (onnx.TensorProto.UINT8 if unsigned else onnx.TensorProto.INT8) for t in converted.graph.initializer)
    opts=ort.SessionOptions(); opts.intra_op_num_threads=1; opts.inter_op_num_threads=1
    session=ort.InferenceSession(str(target),sess_options=opts,providers=['CPUExecutionProvider'])
    output=session.run(None,{'x':np.ones((2,16),dtype=np.float32)})[0]
    assert output.shape == (2,2) and np.isfinite(output).all()


def fake_evidence(r, *, bot='github-actions[bot]', head='a'*40):
    raw=m.a.canonical({'report':r,'aggregate_public_files':{}})
    frame={'schema':'stage1-aggregate-frame-v1','run_id':'100','head_sha':head,'part':1,'parts':1,
           'bytes':len(raw),'sha256':m.a.sha(raw),'data':m.a.b64(zlib.compress(raw))}
    body=m.transport.MARKER+'\n```json\n'+json.dumps(frame)+'\n```'
    run={'path':m.WORKFLOW,'head_branch':m.BRANCH,'run_attempt':1,'status':'completed','event':'workflow_dispatch',
         'created_at':'2026-12-03T00:00:00Z','head_sha':'a'*40,'display_title':'V7 integrity / fixtures / '+m.REGISTRATION}
    def api(path):
        if path == 'actions/runs/100': return run
        if path.startswith('issues/28/comments?'): return [{'body':body,'user':{'login':bot}}]
        if path.endswith('/artifacts?per_page=100'): return {'total_count':0,'artifacts':[]}
        if path.endswith('/jobs?per_page=100'): return {'total_count':0,'jobs':[]}
        raise AssertionError('unexpected authored API request')
    return api


@pytest.mark.parametrize('failed',[False,True])
def test_transport_preserves_actual_success_and_failure_without_weights_or_dataset_download(tmp_path, failed):
    r=report(failed); m.fetch(100,tmp_path,api=fake_evidence(r))
    assert json.loads((tmp_path/'fixtures.json').read_text())['all_pass'] is (not failed)
    assert json.loads((tmp_path/'_verified-run.json').read_text())['task_or_speed_acceptance_claimed'] is False


@pytest.mark.parametrize('kwargs',[{'bot':'not-ci'},{'head':'b'*40}])
def test_wrong_bot_or_head_never_authenticates(tmp_path, kwargs):
    with pytest.raises(ValueError): m.fetch(100,tmp_path,api=fake_evidence(report(),**kwargs))


@pytest.mark.parametrize('patch',[{'tests':True},{'failures':1},{'skipped':1},{'document_text':'forbidden payload'}, {'corpora_opened':True}])
def test_invented_green_or_plaintext_scope_claims_fail(patch):
    with pytest.raises(ValueError): m.validate({**report(),**patch})
