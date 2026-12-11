"""Authored synthetic fixtures only. No corpus/pretrained downloads or task fits."""
import ast
import copy
import json
from pathlib import Path
import pytest
from tools import stage1_modern_encoder as m


def tiny():
    from transformers import ModernBertConfig,ModernBertModel,PreTrainedTokenizerFast
    from tokenizers import Tokenizer
    from tokenizers.models import WordLevel
    from tokenizers.pre_tokenizers import Whitespace
    m.deterministic()
    config=ModernBertConfig(vocab_size=48,hidden_size=16,intermediate_size=32,num_hidden_layers=2,
        num_attention_heads=2,max_position_embeddings=512,local_attention=16,
        global_attn_every_n_layers=2,reference_compile=False,attention_dropout=0.,
        embedding_dropout=0.,mlp_dropout=0.,pad_token_id=0,cls_token_id=1,sep_token_id=2)
    config._attn_implementation='eager'
    base=ModernBertModel(config).eval()
    words={'[PAD]':0,'[CLS]':1,'[SEP]':2,'[UNK]':3,**{f'слово{i}':i+4 for i in range(44)}}
    backend=Tokenizer(WordLevel(words,unk_token='[UNK]'));backend.pre_tokenizer=Whitespace()
    tokenizer=PreTrainedTokenizerFast(tokenizer_object=backend,pad_token='[PAD]',cls_token='[CLS]',sep_token='[SEP]',unk_token='[UNK]')
    return base,tokenizer


def synthetic_rows():
    return [{'ids':[1,4+i,2,12+i,2],'label':i%2,'weight':1.} for i in range(8)]


def test_only_two_frozen_candidate_slots_and_decimal530MB():
    p=m.plan()
    assert p['candidates']==m.CANDIDATES and p['maximum_candidates']==2
    assert p['beta']==.1 and p['minimum_absolute_F1_gain']==.005
    assert p['weight_budget_bytes']==530000000
    assert p['fresh_fits_per_candidate']==p['independent_refits_per_candidate']==6


@pytest.mark.parametrize('bad',[
    {'sha':'branch-name','created_year':2025},
    {'sha':'a'*40,'created_year':2024},
    {'sha':'a'*39,'created_year':2026},
])
def test_missing_immutable_or_modern_upstream_fails(bad):
    with pytest.raises(ValueError):m.validate_upstream('deepvk/RuModernBERT-small','patched-tokenizer',bad,'apache-2.0')


@pytest.mark.parametrize('model,revision,license_id',[
    ('old/rubert','patched-tokenizer','apache-2.0'),
    ('deepvk/RuModernBERT-small','main','apache-2.0'),
    ('deepvk/RuModernBERT-small','patched-tokenizer',None),
])
def test_no_old_model_main_or_unverified_license_fallback(model,revision,license_id):
    with pytest.raises(ValueError):m.validate_upstream(model,revision,{'sha':'a'*40,'created_year':2025},license_id)


def test_verified_upstream_accepts_only_declared_scope():
    assert m.validate_upstream('deepvk/RuModernBERT-base','patched-tokenizer',{'sha':'a'*40,'created_year':2025},'apache-2.0')=='a'*40


def test_native_eager_attention_and_hidden_shapes_are_real_on_authored_model():
    import torch
    base,tokenizer=tiny();ids,mask=m.padded(synthetic_rows()[:2],tokenizer.pad_token_id)
    with torch.inference_mode():result=base(input_ids=ids,attention_mask=mask,output_attentions=True)
    assert result.last_hidden_state.shape==(2,5,16)
    assert len(result.attentions)==2 and all(a.shape==(2,2,5,5) for a in result.attentions)
    assert torch.isfinite(result.last_hidden_state).all()


def test_actual_native_modernbert_int8_safe_offline_roundtrip(tmp_path):
    import torch
    base,tokenizer=tiny();model=m.joint(base).eval()
    out=tmp_path/'int8'
    quantized,record=m.quantize(model,tokenizer,out,{'sha':'a'*40},123,530000000)
    assert record['quantized_Linear_modules']>0
    assert record['new_CE_state_bytes']==(out/m.WEIGHTS).stat().st_size
    assert record['combined_inference_weight_budget_bytes']==record['new_CE_state_bytes']+123
    with m.network_denied():restored,_,again=m.load_quantized(out)
    ids,mask=m.padded(synthetic_rows()[:2],tokenizer.pad_token_id)
    with torch.inference_mode():assert torch.equal(quantized(ids,mask),restored(ids,mask))
    assert record==again and record['state_logical_sha256']==m.state_digest(restored.state_dict())


def test_upstream_omitted_compile_flag_is_explicit_and_manifest_bound(tmp_path):
    base,tokenizer=tiny();out=tmp_path/'runtime-contract'
    m.quantize(m.joint(base),tokenizer,out,{},0,530000000)
    # Known upstream behavior, not a model/protocol change.
    assert 'reference_compile' not in json.loads((out/'config.json').read_text())
    model,_,record=m.load_quantized(out)
    assert model.encoder.config.reference_compile is False
    record['runtime']['reference_compile']=True
    (out/'int8-manifest.json').write_text(json.dumps(record))
    with pytest.raises(ValueError,match='runtime contract'):m.load_quantized(out)


def test_actual_bytes_cannot_be_replaced_by_nominal_parameter_estimate(tmp_path):
    base,tokenizer=tiny()
    _,record=m.quantize(m.joint(base),tokenizer,tmp_path/'tiny-budget',{},0,1)
    assert record['new_CE_state_bytes']>1 and record['weight_budget_met'] is False


def test_modified_int8_weight_bytes_fail_closed(tmp_path):
    base,tokenizer=tiny();out=tmp_path/'modified'
    m.quantize(m.joint(base),tokenizer,out,{},0,530000000)
    with (out/m.WEIGHTS).open('ab') as f:f.write(b'broken')
    with pytest.raises(ValueError,match='SHA/size'):m.load_quantized(out)


def test_joint_padding_preserves_short_input_mask():
    import torch
    ids,mask=m.padded([{'ids':[1,4,2]},{'ids':[1,4,5,2]}],0)
    assert ids.tolist()==[[1,4,2,0],[1,4,5,2]] and mask.tolist()==[[1,1,1,0],[1,1,1,1]]


@pytest.mark.parametrize('change',[
    lambda rows:rows[0].update(weight=float('nan')),
    lambda rows:rows[0].update(weight=-1),
    lambda rows:rows[0].update(ids=[1,-1,2]),
    lambda rows:rows[0].update(ids=[1,2]),
    lambda rows:rows[0].update(document_text='not permitted'),
    lambda rows:rows.append(copy.deepcopy(rows[0])),
    lambda rows:[r.update(label=0) for r in rows],
])
def test_invalid_or_unbounded_encoded_rows_are_rejected(change):
    rows=synthetic_rows();change(rows)
    with pytest.raises(ValueError):m.validate_encoded(rows)


def test_class_cap_not_only_total_window_cap():
    rows=[{'ids':[1,i+4,2],'label':int(i==0),'weight':1.} for i in range(514)]
    with pytest.raises(ValueError):m.validate_encoded(rows)


def test_native_last_block_and_classifier_really_learn_frozen_rest_and_repeat_exact(tmp_path,monkeypatch):
    monkeypatch.setattr(m,'context',lambda stage:None)
    monkeypatch.setattr(m,'protect_payloads',lambda:None)
    monkeypatch.setattr(m,'pretrained',lambda folder:(*tiny(),{}))
    source=tmp_path/'source';source.mkdir()
    (tmp_path/'upstream.json').write_text(json.dumps({'sha':'a'*40}))
    inputs=tmp_path/'inputs.json';inputs.write_text(json.dumps(synthetic_rows()))
    for name in ('first','repeat'):m.fit(source,inputs,tmp_path/name,m.plan(),123)
    a=m.read(tmp_path/'first/fit.json');b=m.read(tmp_path/'repeat/fit.json')
    assert a['frozen_tensors_unchanged'] and a['last_block_changed']
    assert a['offline_strict_reload_exact'] and a['int8']['weight_budget_met']
    assert m.compare_refits(a,b)
    b['learned_tensors_sha256']='f'*64
    with pytest.raises(ValueError,match='refit differs'):m.compare_refits(a,b)


def test_only_frozen_base_risk_is_blended_coordinates_features_and_pair_gate_unchanged():
    from spanver.pair_verifier import blend
    table={'rows':[{'start':0,'end':3,'risk':.4,'head_vector':[1.,2.],
                    'precision_type':'entity','precision_evidence':{'flag':1}}],
           'gate_probability':.72,'atomic_spans':{(0,3)}}
    before=copy.deepcopy(table);changed=blend(table,[.8],.1)
    assert table==before and changed['rows'][0]['risk']==pytest.approx(.44)
    assert changed['gate_probability']==.72 and changed['atomic_spans']=={(0,3)}
    for field in ('start','end','head_vector','precision_type','precision_evidence'):
        assert changed['rows'][0][field]==table['rows'][0][field]


def test_every_candidate_window_processed_not_first_only():
    from spanver.pair_verifier import Inputs,score_rows
    builder=Inputs(lambda text:list(range(4,4+len(text.split()))),1,2,'Документ содержит несколько слов.')
    answer=' '.join('слово' for _ in range(230));rows=[{'start':0,'end':len(answer)-1}]
    seen=[]
    def forward(batch):seen.extend(batch);return [.5]*len(batch)
    scores,counts=score_rows(rows,answer,builder,forward)
    assert scores==[.5] and counts['windows']==3 and len(seen)==3


def test_transitive_donor_exclusions_include_microclaims():
    from tools.final_numeric_v6 import isolate,lineage_join
    a={'pair_id':'a','document_text':'один документ','model_output':'первый ответ'}
    b={'pair_id':'b','document_text':'другой документ','model_output':'второй ответ','donor_pair_id':'a'}
    micro={'pair_id':'micro','document_text':'часть документа','model_output':'изменённая часть','derived_from_pair_id':'b'}
    lineage=lineage_join([a,b],[micro],[])
    assert isolate([micro],[a],lineage)[0]==[]


def test_refit_compares_logical_int8_not_only_train_loss():
    fields=('inputs_sha256','plan_sha256','learned_tensors_sha256','frozen_tensors_sha256','initial_last_block_sha256','learned_last_block_sha256')
    first={**dict.fromkeys(fields,'a'*64),'trainable_parameters':10,'TRAIN_loss':[.9,.8],
           'int8':{'state_logical_sha256':'b'*64}}
    other=copy.deepcopy(first);other['int8']['state_logical_sha256']='c'*64
    with pytest.raises(ValueError):m.compare_refits(first,other)


def test_pretrained_loader_cannot_use_legacy_random_bert_or_remote_code():
    tree=ast.parse((m.ROOT/'tools/stage1_modern_encoder.py').read_text())
    function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='pretrained')
    source=ast.get_source_segment((m.ROOT/'tools/stage1_modern_encoder.py').read_text(),function)
    assert 'AutoModel.from_pretrained' in source and 'use_safetensors=True' in source
    assert 'trust_remote_code=False' in source and 'missing_keys' in source
    assert 'from_config(' not in source and 'BertModel(' not in source


def test_context_refuses_local_or_wrong_branch_operations(monkeypatch):
    monkeypatch.delenv('GITHUB_ACTIONS',raising=False)
    for stage in ('fixtures','preflight','oof','repeat','collect'):
        with pytest.raises(ValueError):m.context(stage)


def test_no_legacy_campaign_main_or_protected_loader_is_invoked():
    source=(m.ROOT/'tools/stage1_modern_encoder.py').read_text();tree=ast.parse(source)
    calls=[ast.unparse(n.func) for n in ast.walk(tree) if isinstance(n,ast.Call)]
    assert not any(name in calls for name in ('n.main','n.silver_stage','n.stack_stage','n.freeze_stage','n.val_stage','n.load_val','prepare_development','prepare_levers_v6.main'))
    assert 'weights_only=False' not in source and 'gh release' not in source


def test_public_collector_is_aggregate_only_and_holds_fixed_multiplicity():
    source=(m.ROOT/'tools/stage1_modern_encoder.py').read_text()
    assert "if k not in {'gold_folds','preflight'}" in source
    assert "else 1. for slot in ('small','base')" in source
    assert 'family_size=2' in source
