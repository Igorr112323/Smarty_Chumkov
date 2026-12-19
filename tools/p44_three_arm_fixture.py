"""Public fixture, original P26 model members/policies, no corpus or mixed cache.

This is an integration experiment for one routed synthetic row, NOT readiness
for the protected member or a real-data execution tool.
"""
import hashlib, json, os, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools')]
from spanver import ensemble, model_features
from spanver import v7_candidate_stacking as native, v7_system_fusion as fusion
from tools import v7_learning as l, v7_frozen_val as old, final_numeric_v6 as n
from tools.v7_wave3 import STRONGER
from tools.v7_wave5_historical import native_emissions
from tools.v7_engineering_pilot import offline
from tools.p42_canary import Canary, Journal, AccessAbort
from tools.p43_held_features import reconstruct
import p26_inference as inf
import p26_paired as paired
from safetensors.torch import load_file

OUT=ROOT/'out/p44-fixture'
fixture=(ROOT/'tests/fixtures/p42-public-held.jsonl').resolve()
denied=(ROOT/'tests/fixtures/p44-VAL-denied.jsonl').resolve()

class InMemoryEncoded:
    """Build identical input plan without serializing source text or labels."""
    def __init__(self, rows, tokenizer):
        self.rows={r['pair_id']:r for r in rows};self.tokenizer=tokenizer
    def __call__(self,pid):
        from spanver.v7_windows import native_pair_streams, build_window_plan
        row=self.rows[pid]
        context,answer,cls,sep=native_pair_streams(self.tokenizer,row['document_text'],row['model_output'])
        return build_window_plan(context,answer,cls_id=cls,sep_id=sep,**l.RECIPE['window']),None


def source_setup(fold):
    """Only allowlisted model/config members; never reads source corpus/cache."""
    provenance=json.loads((ROOT/'docs/reports/held-provenance.json').read_text())
    inventory=json.loads((ROOT/'docs/reports/p26-source-preflight.json').read_text())
    recs={r['name']:r for r in inventory['source_artifacts'] if r['fold']==fold}
    def get(kind,name): return inf.extract(recs[name],OUT/'sources'/kind)
    base=get('base',f'v7-wave3-gold-e6-tv0-base-{fold}-refit-A')
    native_dir=get('native',f'v7-wave3-meta-gold-e6-tv0-outer-{fold}')
    gbm=get('fusion',f'v7-wave5-gbm-small-outer-{fold}')
    hist=get('historical',f'v7-wave5-historical-{fold}-refit-A')
    item={'base':base,'native_head':l.read(native_dir/'stronger-native-head.json'),
          'gbm_head':l.read(gbm/'head.json'),
          'gbm_policy':l.read(gbm/'C-selected-policies.json')['gbm-small__fpr_budget']}
    assert item['gbm_head']['variant']=='gbm-small' and not item['gbm_head']['C_or_T_used_for_fit']
    item['families']={}
    for fam in ('winner','silver','baseline'):
        d=hist/'final'/fam;proof=l.read(d/'fit-result.json')
        assert inf.file_sha(d/'base-models.json')==proof['model_sha256'] and inf.file_sha(d/'idf.json')==proof['idf_sha256']
        item['families'][fam]=(l.read(d/'base-models.json'),l.read(d/'idf.json'))
    head=hist/'system-meta/model.json';assert inf.file_sha(head)==l.read(hist/'system-meta/actual-fit.json')['model_sha256']
    item['system_head']=l.read(head)
    policy=provenance['original_frozen_policies']; name=f'folds/{fold}/original-frozen-policy.json'
    polrec={'artifact_id':policy['artifact_id'],'artifact_sha256':policy['archive_sha256'],'members_sha256':{name:policy['members_sha256'][name]}}
    pd=inf.extract(polrec,OUT/'sources'/'policy'); raw=l.read(pd/name)
    item['frozen_policy']={k:raw[k] for k in ('threshold','decoder')}
    recipe,recipe_sha=inf.decision();assert recipe_sha==provenance['recipe']['result_json_sha256']
    l.RECIPE=recipe;l.OUT=OUT
    model,tokenizer,_=l.provision_small()
    state=load_file(str(base/'refit-model.safetensors'),device='cpu')
    model.load_state_dict(state,strict=True)
    proof=l.read(base/'fit/fit.json');assert proof['complete_schedule'] and l.tensor_sha(model.state_dict())==proof['final_model_sha256']
    return item,model,tokenizer


def score_synthetic(rows, cache, item, model, tokenizer):
    """Same P26 math, with input window plans kept only in memory."""
    with offline(): encoder=l.infer(model,InMemoryEncoded(rows,tokenizer),rows)
    _,lexical=old.apply_lexical(rows,encoder,item['base']/'lexical')
    original=native.PARAMETERS
    try:
        native.PARAMETERS=STRONGER;frozen=native.apply_meta(rows,encoder,lexical,item['native_head'])
    finally: native.PARAMETERS=original
    tables={name:n.score_base(rows,model_v,idf,name,cache) for name,(model_v,idf) in item['families'].items()}
    system=native_emissions(rows,n.combine_tables(rows,tables,'gbm',item['system_head']))
    gbm=fusion.apply_meta(rows,{'small':encoder},lexical,system,item['gbm_head'])
    return frozen,gbm


def main():
    assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch'
    # Known authored fixture only, initially read for routing before real guard:
    # actual full-path test below opens the same fixture with canary active.
    itemrow=json.loads(fixture.read_text(encoding='utf-8'))
    fold=old.route(itemrow);item,model,tokenizer=source_setup(fold)
    weights=Path('/tmp/p43-encoder');expected='0c9bc782f0395f436c3de02adf16e91db3d2ae4240831b1bcf59af3f62862cf0'
    assert model_features.weights_sha(weights)==expected
    bundle=model_features.load_model(weights)
    # Compare original encoded plans to our memory-only version on authored fixture.
    native_plan,_=l.Encoded([itemrow],tokenizer,OUT/'fixture-original-plan')(itemrow['pair_id'])
    memory_plan,_=InMemoryEncoded([itemrow],tokenizer)(itemrow['pair_id'])
    signature=lambda p: [(tuple(w.input_ids),tuple(w.attention_mask)) for w in p.windows]
    assert signature(native_plan)==signature(memory_plan) and native_plan.audit()==memory_plan.audit()
    # Warm imports and memory paths with the same public fixture before canary.
    raw,_=ensemble.feature_table(bundle,itemrow['model_output'],itemrow['document_text'])
    synthetic_cache=n.oof.sanitized_cache({itemrow['pair_id']:raw})
    score_synthetic([itemrow],synthetic_cache,item,model,tokenizer)
    lexical=[(item['base']/'lexical'/'model.json').resolve(),(item['base']/'lexical'/'idf.json').resolve()]
    journal=Journal(OUT/'access.jsonl')
    try:
        with Canary([fixture,*lexical],[denied],journal) as guard:
            try:open(denied,encoding='utf-8')
            except AccessAbort:pass
            else:raise AssertionError('fixture deny failed')
            with open(fixture,encoding='utf-8') as f:rows=[json.loads(line) for line in f if line.strip()]
            assert len(rows)==1 and rows[0]['pair_id']=='public-example-1' and old.route(rows[0])==fold
            real_cache,summary=reconstruct(rows,{'public-example-1'},{'fixture-val'},
              lambda a,d:ensemble.feature_table(bundle,a,d),
              lambda event,data:journal.record(event,json.dumps(data,sort_keys=True)),source_member_sha256='0'*64)
            cache=n.oof.sanitized_cache(real_cache)
            frozen,gbm=score_synthetic(rows,cache,item,model,tokenizer)
            arms,_=paired.measure(rows,frozen,gbm,item['frozen_policy'],item['gbm_policy'])
            assert set(arms)=={'P26','frozen','GBM+small'} and guard.opened==guard.allow
    finally:journal.close()
    result={'scope':'public fixture only, one routing fold, three registered prediction arms; no HELD or VAL',
       'fold':fold,'arms_executed':sorted(arms),'source_sha_p37_verified':True,'mixed_cache_opened':False,
       'guard_active_during_feature_and_all_three_arms':True,'fixture_allowlist_exact':True,
       'fixture_val_path_test':'ABORT','encoded_plan_exact':True,'feature_sha':summary['output_feature_stream_sha256'],
       'held_only_path_ready':False,'no_real_member_opened':True}
    OUT.mkdir(parents=True,exist_ok=True);(OUT/'result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print('::notice title=P44-Integration-Fixture::'+json.dumps(result,separators=(',',':')))
if __name__=='__main__':main()
