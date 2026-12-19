"""Single authorized P26 VAL evaluation; no policy selection, fitting or held."""
import hashlib,json,os,sys
from pathlib import Path
import p24a_full5 as a
import p25_fallback as p
import p26_paired as shared
import p26_inference as inf
import v7_ac_collect as v
from tools import v7_frozen_val as historical
from tools.protocol_common import _append_access_record
PHASE='initial';OPENED=False
PINS={'tools/p26_paired.py':'e43ce8b2bc6946b60ce9724c2a6128102fa0dbca86b8e868e739f63792531524','tools/p26_inference.py':'038566abaef96a748213459337c66ac0a779578ce753d0c2f5008919a646c332','docs/reports/p26-c-reproduction.json':'24ad9109291b74e553777054f49a73a91d7b2b250dbed75015fa5ac71ab2909c','docs/reports/p26-inference-c-check.json':'5f9e7a33ef07321a7140d19d4a7080712fc9eb2feb7b4ff3c834cb39e279b14c','docs/reports/p26-val-profile.json':'d848b6829723bf6967bd867801e9a58cd75481074e25430c9bea3752280e2265'}

def run():
 global PHASE,OPENED
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and os.environ.get('SPANVER_ACCEPTANCE')=='1'
 Path('out').mkdir(exist_ok=True);journal=Path('out/p26-val-access-journal.jsonl');assert not journal.exists()
 PHASE='pre_VAL_pins_and_canary'
 for path,digest in PINS.items():assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==digest
 c=json.loads(Path('docs/reports/p26-c-reproduction.json').read_text());check=json.loads(Path('docs/reports/p26-inference-c-check.json').read_text());profile=json.loads(Path('docs/reports/p26-val-profile.json').read_text());assert c['status']=='C-reproduction: exact match' and check['status']=='passed' and profile['threshold']==.65 and c['shared_evaluator_sha256']==PINS['tools/p26_paired.py']
 can=a.canary();plan=p.setup();assert sum(len(e[0]) for e in plan)==551
 _append_access_record(journal,{'phase':'C_only_before_VAL','run_id':int(os.environ['GITHUB_RUN_ID']),'canary':can,'C_journal':c['access_journal'],'C_exact_reproduction_run':c['run_id'],'C_inference_sample_parity_run':check['run_id'],'profile_sha256':PINS['docs/reports/p26-val-profile.json'],'VAL_opened':False,'held_opened':False})
 PHASE='pre_VAL_model_assembly';models,model,tokenizer,cachepath,recipe_sha=inf.prepare();assert recipe_sha==check['recipe_sha256'] and inf.file_sha(cachepath)==check['feature_cache_sha256']
 for f,e in enumerate(plan):assert models[f]['gbm_policy']==e[5]
 _append_access_record(journal,{'phase':'assembled_before_VAL','all_five_model_members_sha256_file':'docs/reports/p26-source-preflight.json','recipe_sha256':recipe_sha,'feature_mixed_member_sha256':inf.file_sha(cachepath),'routing':'sha256(document_text) modulo 5, original v7 frozen VAL routing','VAL_opened':False,'held_opened':False})
 PHASE='VAL_access_intent';_append_access_record(journal,{'phase':'intent_before_VAL_member','member':'registry/val.jsonl','member_sha256_expected':'1385f00a8cdc7f7a9b0a62936a2e9c51583c881971dfc817e13fc58c41140845','profile_sha256':PINS['docs/reports/p26-val-profile.json'],'held_opened':False})
 OPENED=True;PHASE='VAL_opened_once';rows=historical.val_rows(inf.OUT/'VAL-source',PINS['docs/reports/p26-val-profile.json']);ids=[r['pair_id'] for r in rows];assert len(ids)==150 and len(set(ids))==150 and sum(len(r['spans']) for r in rows)==49
 # The gold archive exposes only the exact approved VAL member; no held member opened.
 cache,dropped=inf.read_features(cachepath,ids,'val');_append_access_record(journal,{'phase':'VAL_selected','VAL_member_sha256':'1385f00a8cdc7f7a9b0a62936a2e9c51583c881971dfc817e13fc58c41140845','VAL_pairs':len(ids),'VAL_gold_spans':49,'VAL_archive_nonselected_members_opened':0,'mixed_feature_member_sha256':inf.file_sha(cachepath),'feature_admitted_pairs':len(cache),'feature_dropped_nonselected_records':dropped,'held_opened':False})
 folds=[]
 for f,e in enumerate(plan):
  PHASE='VAL_scoring_fold_'+str(f);targets=[row for row in rows if historical.route(row)==f];subset={r['pair_id']:cache[r['pair_id']] for r in targets};fs,gs=inf.score(targets,subset,f,models,model,tokenizer);arms,_=shared.measure(targets,fs,gs,e[3],e[5]);folds.append({'fold':f,'pairs':len(targets),'arms':arms});print('P26_VAL_FOLD_COMPLETE',f,len(targets),flush=True)
 pooled={}
 for name in ('P26','frozen','GBM+small'):
  counts=[sum(f['arms'][name]['counts'][i] for f in folds) for i in range(7)];pair=[sum(f['arms'][name]['pair_counts'][i] for f in folds) for i in range(4)];f1,fpr=v.prior.rates(counts);pooled[name]={'counts':counts,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
 assert sum(f['pairs'] for f in folds)==150 and all(pooled[n]['counts'][0]+pooled[n]['counts'][2]==49 for n in pooled)
 delta={name:{'span_f1_delta':pooled['P26']['span_f1']-pooled[name]['span_f1'],'token_fpr_delta':pooled['P26']['token_fpr']-pooled[name]['token_fpr']} for name in ('frozen','GBM+small')};result={'scope':'one authorized reused VAL150/49, fixed C threshold, paired; historical VAL exposure; held closed','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'profile_sha256':PINS['docs/reports/p26-val-profile.json'],'routing':'sha256(document_text) modulo 5','folds':folds,'pooled':pooled,'paired_point_differences':delta,'winner':pooled['P26']['span_f1']>.372 and pooled['P26']['token_fpr']<=.4,'new_fits':0,'VAL_policy_search':0,'held_opened':False}
 Path('out/p26-val-result.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')));_append_access_record(journal,{'phase':'completed_once','pairs':len(ids),'result':'out/p26-val-result.json','held_opened':False});PHASE='complete'
if __name__=='__main__':
 try:run()
 except BaseException as e:
  Path('out').mkdir(exist_ok=True);Path('out/p26-val-phase.json').write_text(json.dumps({'phase':PHASE,'error_type':type(e).__name__,'error':str(e)[:200],'VAL_access_intent_reached':OPENED,'held_opened':False}));print('P26_VAL_FAILURE',PHASE,type(e).__name__,flush=True);sys.exit(1)
