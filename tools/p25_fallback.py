"""P25 policy-only frozen-empty fallback: C sweep or fixed policy T, never both."""
import hashlib,json,math,os,sys
from pathlib import Path
import v7_ac_collect as v
import p11_teacher_full5 as p
import p14_p15_full5 as h
import p24_c_gates as prev
import p24a_full5 as a
from spanver.v7_candidate_stacking import decode_policy
PHASE='initial'
GRID=[round(i*.05,2) for i in range(21)]
FAMILIES=('best','conservative')

def gbm_binding(f):
 aid,size,digest=prev.GBM[f];return v.reader.Binding(48482146980,'f6218dc4089d512fb0ca5499ce698ff84be94a30',aid,f'v7-wave5-gbm-small-outer-{f}',size,digest)

def setup():
 # P24-A helper merely authenticates fold memberships and original frozen policies.
 _,plan=a.fixed();result=[]
 for f,(cids,tids,spec,policy,_) in enumerate(plan):
  binding=gbm_binding(f);chain=v.reader.strict_json(v.p4_member(binding,'executed-DAG.json'));assert chain['C_calibration_ids']==cids and chain['outer_target_ids']==tids
  raw=v.p4_member(binding,'C-selected-policies.json');gp=v.reader.strict_json(raw)['gbm-small__fpr_budget'];result.append((cids,tids,spec,policy,binding,gp,v.reader.sha(raw)))
 return result

def pick_gbm(binding,ids):
 # Both payloads deserialized and immediately screened on IDs, no non-selected values inspected.
 raw=v.p4_member(binding,'C-T-emissions.json');sha=v.reader.sha(raw);mixed=json.loads(raw);emissions=mixed['gbm-small']
 goldraw=v.p4_member(p.GOLD,'registry/gold-qc.json');assert v.reader.sha(goldraw)==a.GOLD_SHA;gold=json.loads(goldraw);out=v.p4_filter_c(gold['items'],emissions,ids);del raw,mixed,emissions,goldraw,gold
 for pid in ids:
  _,src=v.p4_c_row(out,ids,pid);assert len(src['coordinates'])==len(src['probabilities']) and all(math.isfinite(float(x)) and 0<=float(x)<=1 for x in src['probabilities'])
 return out,sha

def row_pred(row,frozen,gbm,gpolicy,threshold):
 if frozen or threshold is None:return frozen
 return decode_policy(row['model_output'],gbm,{'threshold':threshold,'decoder':gpolicy['decoder']})

def context(entry,ids):
 _,_,spec,policy,binding,gp,_=entry;fs,fs_sha=a.member_selected(spec,ids);gs,gs_sha=pick_gbm(binding,ids);assert fs['C_pairs']==gs['C_pairs'];return fs,gs,fs_sha,gs_sha

def evaluate(ids,fs,gs,policy,gp,threshold):
 gold=fs['gold'];pred={}
 for pid in ids:
  row,src=v.p4_c_row(fs,ids,pid);_,gbm=v.p4_c_row(gs,ids,pid);base=v.p5_predict(row,src['coordinates'],src['probabilities'],policy);pred[pid]=row_pred(row,base,gbm,gp,threshold)
 return h.stats(gold,pred,ids)

def select(rows):
 off=rows[0];feasible=[r for r in rows if r['token_fpr']<=.4]
 def key(r):return (r['span_f1'],-r['counts'][1],-r['token_fpr'],r['threshold'] is None, r['threshold'] if r['threshold'] is not None else 2)
 best=max(feasible,key=key) if feasible else off
 tp=best['counts'][0]-off['counts'][0];retain=max(1,(tp+1)//2)
 if tp<=0:cons=off
 else:
  eligible=[r for r in feasible if r['threshold'] is not None and r['counts'][0]-off['counts'][0]>=retain]
  # Off is admitted only if a nontrivial retained-TP candidate does not exist.
  cons=min(eligible,key=lambda r:(r['counts'][1]-off['counts'][1],-r['counts'][0],r['token_fpr'],-r['threshold'])) if eligible else off
 return best,cons

def c_run(plan,can):
 global PHASE
 folds=[];journal=[]
 for f,e in enumerate(plan):
  PHASE='C_filter_'+str(f);cids,tids,spec,policy,binding,gp,gsha=e;fs,gs,sha,gsha2=context(e,cids);assert fs['emission_records_dropped']==gs['emission_records_dropped']==len(tids)
  rows=[]
  for t in [None,*GRID]:
   r=evaluate(cids,fs,gs,policy,gp,t);r['threshold']=t;rows.append(r)
  best,cons=select(rows);folds.append({'fold':f,'pairs':len(cids),'sweep':rows,'selected':{'best':best['threshold'],'conservative':cons['threshold']}})
  journal.append({'fold':f,'C_pairs':len(cids),'dropped_T_frozen':fs['emission_records_dropped'],'dropped_T_gbm':gs['emission_records_dropped'],'non_C_gold_dropped':fs['gold_records_dropped'],'frozen_member_sha256':sha,'gbm_member_sha256':gsha2,'gbm_C_policy_member_sha256':gsha})
  print('P25_C_FOLD',f,flush=True)
 assert sum(f['pairs'] for f in folds)==551
 pooled={}
 for key in ('off',*FAMILIES):
  rr=[f['sweep'][0] if key=='off' else next(r for r in f['sweep'] if r['threshold']==f['selected'][key]) for f in folds];counts=[sum(r['counts'][i] for r in rr) for i in range(7)];pair=[sum(r['pair_counts'][i] for r in rr) for i in range(4)];f1,fpr=v.prior.rates(counts);pooled[key]={'counts':counts,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
 assert pooled['off']['counts']==[68,93,145,4067,4463,3329,8977]
 out={'scope':'P25 own-C sweep only; no T VAL held','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'grid':GRID,'folds':folds,'pooled':pooled,'access_journal':journal,'canary':can}
 Path('out').mkdir(exist_ok=True);Path('out/p25-c-selection.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')));PHASE='complete'

def t_run(plan,can):
 global PHASE
 raw=Path('docs/reports/p25-c-selection.json').read_bytes();expected=Path('docs/reports/p25-c-selection.sha256').read_text().strip();assert hashlib.sha256(raw).hexdigest()==expected;c=json.loads(raw);assert len(c['folds'])==5 and c['grid']==GRID and c['scope'].startswith('P25 own-C')
 # Fixed vectors bound before T records are touched.
 choices={name:[f['selected'][name] for f in c['folds']] for name in FAMILIES};assert all(x is None or x in GRID for vv in choices.values() for x in vv);folds=[];journals=[]
 for f,e in enumerate(plan):
  PHASE='T_filter_'+str(f);cids,tids,spec,policy,binding,gp,gsha=e;fs,gs,sha,gsha2=context(e,tids);cj=c['access_journal'][f];assert sha==cj['frozen_member_sha256'] and gsha2==cj['gbm_member_sha256'] and gsha==cj['gbm_C_policy_member_sha256'];assert fs['emission_records_dropped']==gs['emission_records_dropped']==len(cids)
  controls,ctrlsha=a.filtered_controls(tids);arms={name:evaluate(tids,fs,gs,policy,gp,choices[name][f]) for name in FAMILIES}
  # Recompute only fixed frozen control, not candidate grid.
  base=evaluate(tids,fs,gs,policy,gp,None);arms.update({name:h.stats(fs['gold'],controls[name],tids) for name in h.NAMES});assert base['counts']==arms[h.NAMES[0]]['counts'] and base['pair_counts']==arms[h.NAMES[0]]['pair_counts']
  folds.append({'fold':f,'pairs':len(tids),'thresholds':{name:choices[name][f] for name in FAMILIES},'arms':arms});journals.append({**cj,'T_pairs':len(tids),'dropped_C_frozen':fs['emission_records_dropped'],'dropped_C_gbm':gs['emission_records_dropped'],'controls_member_sha256':ctrlsha})
  print('P25_T_FOLD',f,flush=True)
 pooled={}
 for name in (*FAMILIES,*h.NAMES):
  counts=[sum(f['arms'][name]['counts'][i] for f in folds) for i in range(7)];pair=[sum(f['arms'][name]['pair_counts'][i] for f in folds) for i in range(4)];f1,fpr=v.prior.rates(counts);pooled[name]={'counts':counts,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
 assert sum(f['pairs'] for f in folds)==551 and all(pooled[n]['counts'][0]+pooled[n]['counts'][2]==213 for n in FAMILIES) and pooled[h.NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[h.NAMES[1]]['counts']==[70,99,143,4211,4136,3185,9304]
 delta={n:{ctrl:{'span_f1_delta':pooled[n]['span_f1']-pooled[ctrl]['span_f1'],'token_fpr_delta':pooled[n]['token_fpr']-pooled[ctrl]['token_fpr']} for ctrl in h.NAMES} for n in FAMILIES};out={'scope':'P25 fixed C-selected policies adaptive TRAIN FULL5, no VAL/held','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'choices':choices,'folds':folds,'pooled':pooled,'paired_point_differences':delta,'winners':[n for n in FAMILIES if pooled[n]['span_f1']>.372 and pooled[n]['token_fpr']<=.4]};journal={'run_id':out['run_id'],'C_selection_sha256':expected,'all_C_choices_pinned_before_T':True,'canary':can,'folds':journals};Path('out').mkdir(exist_ok=True);Path('out/p25-full5.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')));Path('out/p25-access-journal.json').write_text(json.dumps(journal,sort_keys=True,separators=(',',':')));PHASE='complete'

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE');mode=sys.argv[1];assert mode in ('C','T');PHASE='canary';can=a.canary();PHASE='setup';plan=setup();c_run(plan,can) if mode=='C' else t_run(plan,can)
if __name__=='__main__':
 try:run()
 except Exception as exc:
  Path('out').mkdir(exist_ok=True);Path('out/p25-phase.json').write_text(json.dumps({'phase':PHASE,'error_type':type(exc).__name__}));print('P25_FAILED',PHASE,type(exc).__name__,flush=True);sys.exit(1)
