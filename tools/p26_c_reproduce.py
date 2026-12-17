"""C-only exact aggregate replay of the shared P26 paired evaluator."""
import hashlib,json,os,sys
from pathlib import Path
import p25_fallback as p
import p24a_full5 as a
import p26_paired as shared
import v7_ac_collect as v

def run():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
 can=a.canary();plan=p.setup();c=json.loads(Path('docs/reports/p25-c-selection.json').read_text());p24=json.loads(Path('docs/reports/p24-c-gates.json').read_text());profile=json.loads(Path('docs/reports/p26-val-profile.json').read_text());assert profile['threshold']==.65
 folds=[];journal=[]
 for i,e in enumerate(plan):
  ids,tids,spec,policy,binding,gp,gsha=e;fs,gs,sha,gsha2=p.context(e,ids);assert fs['emission_records_dropped']==gs['emission_records_dropped']==len(tids)
  rows=[fs['gold'][pid] for pid in ids];arms,preds=shared.measure(rows,fs['emissions'],gs['emissions'],policy,gp)
  for n,t in [('P26',.65),('frozen',None)]:
   old=next(x for x in c['folds'][i]['sweep'] if x['threshold']==t)
   assert all(arms[n][k]==old[k] for k in ('counts','pair_counts','span_f1','token_fpr')),(i,n)
  empty=[pid for pid in ids if not preds['frozen'][pid]];counts=[sum(v.p5_counts(fs['gold'][pid],preds['GBM+small'][pid])[j] for pid in empty) for j in range(7)]
  assert counts==p24['folds'][i]['empty_gbm_counts'],(i,'GBM-empty')
  folds.append({'fold':i,'pairs':len(ids),'arms':arms,'GBM_empty_counts':counts});journal.append({'fold':i,'C_pairs':len(ids),'dropped_T_frozen':fs['emission_records_dropped'],'dropped_T_gbm':gs['emission_records_dropped'],'non_C_gold_dropped':fs['gold_records_dropped'],'frozen_member_sha256':sha,'gbm_member_sha256':gsha2,'gbm_policy_sha256':gsha});print('P26_C_EXACT',i,flush=True)
 pooled={}
 for n in ('P26','frozen','GBM+small'):
  z=[sum(f['arms'][n]['counts'][j] for f in folds) for j in range(7)];pair=[sum(f['arms'][n]['pair_counts'][j] for f in folds) for j in range(4)];f1,fpr=v.prior.rates(z);pooled[n]={'counts':z,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
 assert pooled['P26']['counts']==profile['own_c_counts_span_token'] and pooled['frozen']==c['pooled']['off']
 result={'scope':'C-only no VAL or held','status':'C-reproduction: exact match','checked':'P26 and frozen per-fold+pooled span/token/answer against P25; GBM-on-frozen-empty per-fold+pooled seven counts against P24; full GBM C computed, no independent published C full-arm reference','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'shared_evaluator_sha256':hashlib.sha256(Path('tools/p26_paired.py').read_bytes()).hexdigest(),'profile_sha256':hashlib.sha256(Path('docs/reports/p26-val-profile.json').read_bytes()).hexdigest(),'canary':can,'folds':folds,'pooled':pooled,'access_journal':journal}
 Path('out/p26-c-reproduction.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 try:Path('out').mkdir(exist_ok=True);run()
 except Exception as e:
  Path('out/p26-c-phase.json').write_text(json.dumps({'error_type':type(e).__name__,'error':str(e)[:160],'VAL_opened':False}));print('P26_C_FAILED',type(e).__name__,str(e)[:160],flush=True);sys.exit(1)
