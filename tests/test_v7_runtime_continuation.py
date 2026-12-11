# SPDX-License-Identifier: MIT
"""Authored tiny random tensors ONLY. No campaign or pretrained state IO."""
from copy import deepcopy
import pytest
from spanver.v7_inputs import digest
from tools import v7_runtime_continuation as r
from tools.v7_checkpoint import save_checkpoint,load_checkpoint
from v7_authored_training import make_engine,advance,assert_tree_equal,deterministic_runtime

pytestmark=pytest.mark.usefixtures("deterministic_runtime")


def runtime_fixture(monkeypatch,*,different=False):
    from spanver import v7_fit_engine as e
    value=e.runtime_fingerprint()
    # SIMULATED metadata only; tests do not claim to own2cores or two real CPUs.
    value.update(affinity_core_count=2,threads=2,interop_threads=1)
    value["CPU"]=dict(value["CPU"])
    if different:value["CPU"]["model name"]+=" AUTHORED-ALTERNATE-CPU-METADATA"
    monkeypatch.setattr(e,"runtime_fingerprint",lambda:deepcopy(value))
    return value


def test_explicit_handoff_preserves_ALL_state_but_strict_reader_still_rejects_changed_CPU(tmp_path,monkeypatch):
    runtime_fixture(monkeypatch);parent=make_engine();advance(parent,3)
    receipt=save_checkpoint(parent,tmp_path/"parent");state=parent.snapshot();before=r.numerical_state_sha(state)
    runtime_fixture(monkeypatch,different=True)
    strict=make_engine(seed=99)
    with pytest.raises(ValueError):load_checkpoint(strict,tmp_path/"parent",expected_manifest_sha256=receipt["manifest_sha256"])
    assert strict.failed
    fresh=make_engine(seed=999)
    transition=r.resume(fresh,tmp_path/"parent",expected_manifest_sha256=receipt["manifest_sha256"],
                        expected_parent_signature_sha256=state["signature_sha256"])
    after=fresh.snapshot()
    assert transition["changed_runtime_fields"]==["CPU"]
    assert transition["restored_next_batch"]==3 and fresh.cursor==3
    assert before==r.numerical_state_sha(after)==transition["numerical_state_sha256_before_and_after"]
    assert not transition["heterogeneous_CPU_bitwise_uninterrupted_equivalence_claimed"]
    assert transition["stateful_continuation_NOT_optimizer_restart"]
    assert after["history_sha256"]!=state["history_sha256"] and after["signature_sha256"]!=state["signature_sha256"]
    for name in ("model","optimizer","scheduler","rng","committed_counts"):
        assert_tree_equal(state[name],after[name])
    advance(fresh)
    assert fresh.cursor==8 and fresh.snapshot()["committed_counts"]["pairs"]==20


@pytest.mark.parametrize("fault",["source","loss","schedule","torch","libc","threads","dtype","determinism"])
def test_only_CPU_identity_capability_may_change_never_versions_bindings_or_numerical_plan(monkeypatch,fault):
    runtime_fixture(monkeypatch);engine=make_engine();parent=deepcopy(engine.signature);current=deepcopy(parent)
    if fault=="source":current["binding"]["source_inventory_sha256"]="0"*64
    elif fault=="loss":current["loss"]["gamma"]=2.
    elif fault=="schedule":current["schedule"]["total_optimizer_updates"]+=1
    elif fault=="torch":current["runtime"]["torch"]="AUTHORED-DIFFERENT-VERSION"
    elif fault=="libc":current["runtime"]["libc"]=["glibc","other"]
    elif fault=="threads":current["runtime"]["threads"]=4
    elif fault=="dtype":current["runtime"]["default_dtype"]="torch.float64"
    else:current["runtime"]["deterministic"]=False
    with pytest.raises(ValueError):r.validate_transition(parent,current)


def test_same_runtime_handoff_matches_uninterrupted_fit_every_state_and_RNG(tmp_path,monkeypatch):
    runtime_fixture(monkeypatch);parent=make_engine();advance(parent,4)
    receipt=save_checkpoint(parent,tmp_path/"same");signature=parent.signature_sha256
    expected_draws=advance(parent);expected=parent.snapshot()
    fresh=make_engine(seed=998)
    transition=r.resume(fresh,tmp_path/"same",expected_manifest_sha256=receipt["manifest_sha256"],
                        expected_parent_signature_sha256=signature)
    assert transition["changed_runtime_fields"]==[]
    assert advance(fresh)==expected_draws
    assert_tree_equal(expected,fresh.snapshot())


def test_bad_external_parent_pin_aborts_before_any_tensor_deserialization(tmp_path,monkeypatch):
    import torch
    runtime_fixture(monkeypatch);parent=make_engine();advance(parent,1)
    receipt=save_checkpoint(parent,tmp_path/"pinned")
    def forbidden(*a,**k):pytest.fail("untrusted continuation bytes reached torch.load")
    monkeypatch.setattr(torch,"load",forbidden);fresh=make_engine()
    with pytest.raises(ValueError):r.resume(fresh,tmp_path/"pinned",expected_manifest_sha256=receipt["manifest_sha256"],
                                          expected_parent_signature_sha256="f"*64)
    assert fresh.failed and fresh.cursor==0


def test_state_digest_detects_optimizer_moment_scheduler_and_RNG_changes(monkeypatch):
    runtime_fixture(monkeypatch);parent=make_engine();advance(parent,1);state=parent.snapshot()
    before=r.numerical_state_sha(state)
    for field in ("model","optimizer","scheduler","rng"):
        altered=deepcopy(state)
        if field=="model":altered[field][next(iter(altered[field]))].view(-1)[0]+=1
        elif field=="optimizer":altered[field]["state"][0]["exp_avg"].view(-1)[0]+=1
        elif field=="scheduler":altered[field]["last_epoch"]+=1
        else:altered[field]["torch_cpu"][0]^=1
        assert r.numerical_state_sha(altered)!=before


def test_tiny_authored_modernbert_driver_sections_use_one_schedule_and_exact_cursor(tmp_path,monkeypatch):
    import torch
    from transformers import ModernBertConfig,ModernBertModel
    from spanver.v7_token_model import build_token_classifier
    from spanver.v7_windows import TokenStream,build_window_plan
    from tools import v7_learning as l
    config=ModernBertConfig(vocab_size=32,hidden_size=8,intermediate_size=16,num_hidden_layers=2,
        num_attention_heads=2,max_position_embeddings=64,local_attention=8,global_attn_every_n_layers=2,
        reference_compile=False,pad_token_id=0,cls_token_id=1,sep_token_id=2)
    config._attn_implementation="eager"
    initial=build_token_classifier(ModernBertModel(config)).train()
    context=TokenStream("Г Д Е",[3,4,5],[(0,1),(2,3),(4,5)])
    answer=TokenStream("А Б В",[6,7,8],[(0,1),(2,3),(4,5)])
    plan=build_window_plan(context,answer,cls_id=1,sep_id=2,max_length=16,context_capacity=8,answer_capacity=5,context_overlap=0,answer_overlap=0)
    def encoded(_):return plan,torch.tensor([0,1,0],dtype=torch.long)
    phases=[{"phase":"synthetic","epochs":2,"members":[{"pair_id":"authored-s1","source":"synthetic","weight":1.},
                                                               {"pair_id":"authored-s2","source":"synthetic","weight":1.}]}]
    monkeypatch.setattr(l,"source_inventory",lambda:{"AUTHORED-ONLY":"a"*64})
    monkeypatch.setattr(l,"ROOT",tmp_path)
    original_read=l.read
    monkeypatch.setattr(l,"read",lambda p:{"models":{"small":{"files":{"tokenizer.json":{"sha256":"b"*64}}}}} if p==tmp_path/l.MODEL_AUDIT else original_read(p))
    for key,value in {"effective_batch_size":1,"pretrain_max_updates":None,"gamma":0.}.items():monkeypatch.setitem(l.RECIPE,key,value)
    # The driver uses the actual adapter too; metadata still from this same host.
    runtime_fixture(monkeypatch)
    first_model=deepcopy(initial);torch.manual_seed(882)
    first=l.fit(first_model,encoded,phases,{"name":"synthetic-pretrain"},tmp_path/"section-0",seconds=None,
                input_identity={"AUTHORED":"two-short-rows"},checkpoint=True,max_new_updates=2)
    assert first["optimizer_updates"]==2 and not first["complete_schedule"]
    assert first["completed_epochs_by_phase"]=={"synthetic":1}
    second_model=deepcopy(initial)
    second=l.fit(second_model,encoded,phases,{"name":"synthetic-pretrain"},tmp_path/"section-1",seconds=None,
        input_identity={"AUTHORED":"two-short-rows"},checkpoint=True,max_new_updates=2,
        resume_from={"fit_report":first,"consumed_path":tmp_path/"section-0/consumed-ids.json","checkpoint_directory":tmp_path/"section-0/checkpoint"})
    assert second["section_start_batch"]==2 and second["optimizer_updates"]==4 and second["complete_schedule"]
    assert second["completed_epochs_by_phase"]=={"synthetic":2}
    assert second["committed_counts"]["synthetic_pairs"]==4 and second["consumed_unique_synthetic_pairs"]==2
    assert len(second["cross_job_continuations"])==1
    assert second["cross_job_continuations"][0]["restored_next_batch"]==2
    continuous_model=deepcopy(initial);torch.manual_seed(882)
    continuous=l.fit(continuous_model,encoded,phases,{"name":"synthetic-pretrain"},tmp_path/"continuous",seconds=None,
        input_identity={"AUTHORED":"two-short-rows"},checkpoint=True)
    assert continuous["final_model_sha256"]==second["final_model_sha256"]
    assert continuous["committed_counts"]==second["committed_counts"]
    assert continuous["schedule"]==first["schedule"]==second["schedule"]


def test_explicit_source_revision_and_CPU_dispatch_metadata_preserve_every_numerical_state(tmp_path,monkeypatch):
    from spanver import v7_fit_engine as e
    runtime_fixture(monkeypatch);parent=make_engine();advance(parent,3)
    pinned=save_checkpoint(parent,tmp_path/'source-parent');old=parent.snapshot()
    expected_draws=advance(parent);expected=parent.snapshot()
    # Authored metadata simulation ONLY, not a heterogeneous-CPU numerical
    # equivalence claim. Model/AdamW/scheduler/RNG/cursor MUST still be exact.
    new=deepcopy(old['signature']['runtime']);cap=new['torch_cpu_capability']
    other='AVX2' if cap!='AVX2' else 'AVX512'
    new['torch_build']=new['torch_build'].replace('  - CPU capability usage: '+cap,'  - CPU capability usage: '+other)
    new['torch_cpu_capability']=other
    monkeypatch.setattr(e,'runtime_fingerprint',lambda:deepcopy(new))
    binding=deepcopy(old['signature']['binding']);binding['source_inventory_sha256']='a'*64
    proof={'schema':'v7-explicit-unchanged-pretrain-source-transition-v1',
        'parent_source_inventory_sha256':old['signature']['binding']['source_inventory_sha256'],
        'child_source_inventory_sha256':'a'*64,'unchanged_fit_numerical_AST_sha256':'b'*64,
        'source_compatibility_proof_sha256':'c'*64}
    strict=make_engine(binding=binding)
    with pytest.raises(ValueError):load_checkpoint(strict,tmp_path/'source-parent',expected_manifest_sha256=pinned['manifest_sha256'])
    child=make_engine(seed=123,binding=binding)
    got=r.resume(child,tmp_path/'source-parent',expected_manifest_sha256=pinned['manifest_sha256'],
        expected_parent_signature_sha256=old['signature_sha256'],source_transition=proof)
    assert got['explicit_source_only_transition']==proof and got['restored_next_batch']==3
    assert got['all_numerical_state_unchanged'] and got['handoff_has_no_optimizer_step']
    assert 'torch_build' in got['changed_runtime_fields']
    assert r.numerical_state_sha(old)==r.numerical_state_sha(child.snapshot())
    assert advance(child)==expected_draws
    current=child.snapshot()
    for field in ('model','optimizer','scheduler','rng','committed_counts'):
        assert_tree_equal(expected[field],current[field])
    assert not got['heterogeneous_CPU_bitwise_uninterrupted_equivalence_claimed']
