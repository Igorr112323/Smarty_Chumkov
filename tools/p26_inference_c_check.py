"""Rebuild one fixed saved C example per fold for source/inference parity, no VAL."""
import json,os,sys
from pathlib import Path
import p25_fallback as p
import p26_inference as inf
import p26_paired as ev
import p24a_full5 as a
PHASE='before'

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
 PHASE='fixed_saved_C';plan=p.setup();samples=[];journal=[]
 for f,e in enumerate(plan):
  ids,tids,_,fp,_,gp,_=e;fs,gs,sha,gsha=p.context(e,ids);pid=ids[0];samples.append((fs['gold'][pid],fs['emissions'][pid],gs['emissions'][pid],fp,gp));journal.append({'fold':f,'C_pairs':len(ids),'C_samples':1,'dropped_T_frozen':fs['emission_records_dropped'],'dropped_T_gbm':gs['emission_records_dropped'],'frozen_member_sha256':sha,'gbm_member_sha256':gsha});del fs,gs
 PHASE='prepare_models_without_VAL';models,model,tokenizer,path,recipe_sha=inf.prepare();cache,dropped=inf.read_features(path,[s[0]['pair_id'] for s in samples],'train');out=[]
 for f,(row,fs,gs,fp,gp) in enumerate(samples):
  PHASE='C_inference_'+str(f);frozen,gbm=inf.score([row],{row['pair_id']:cache[row['pair_id']]},f,models,model,tokenizer);pid=row['pair_id'];got=(frozen[pid],gbm[pid]);refs=(fs,gs);errors=[]
  for x,y in zip(got,refs):
   assert x['coordinates']==y['coordinates'] and len(x['probabilities'])==len(y['probabilities']);errors.append(max((abs(q-r) for q,r in zip(x['probabilities'],y['probabilities'])),default=0.))
  actual=ev.predictions(row,*got,fp,gp);expected=ev.predictions(row,*refs,fp,gp)
  assert all([(x['start'],x['end']) for x in actual[n]]==[(x['start'],x['end']) for x in expected[n]] for n in actual)
  assert max(errors)<1e-4;out.append({'fold':f,'candidate_prob_max_abs_diff':errors,'all_three_predicted_spans_equal':True});print('P26_C_INFERENCE_PARITY',f,flush=True)
 output={'status':'passed','scope':'one own-C sample per fold; model inference compared to original frozen + GBM score sources; no VAL/held','run_id':int(os.environ['GITHUB_RUN_ID']),'folds':out,'recipe_sha256':recipe_sha,'feature_cache_sha256':inf.file_sha(path),'feature_cache_non_selected_records_dropped':dropped,'canary':a.canary(),'access_journal':journal}
 Path('out/p26-inference-c-check.json').write_text(json.dumps(output,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 try:Path('out').mkdir(exist_ok=True);run()
 except BaseException as e:
  Path('out/p26-inference-phase.json').write_text(json.dumps({'phase':PHASE,'error_type':type(e).__name__,'error':str(e)[:300],'VAL_opened':False}));print('P26_INFERENCE_C_FAILED',PHASE,type(e).__name__,str(e)[:300],flush=True);sys.exit(1)
