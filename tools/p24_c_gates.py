"""P24: source-bound own-C near-miss diagnostics, no fit and no target data."""
import json,os,sys
from pathlib import Path
import v7_ac_collect as v
import p14_p15_full5 as h
import p11_teacher_full5 as p
from spanver.v7_candidate_stacking import decode_policy

GBM=[(16372144923,894822,'4af1634ae29155b11126250a0f721a7977f446c950fd442b352ece18f390daf9'),(16372504034,858365,'0bf16631e4344b33cbf066b3eaf2737229e96beb29a1dfd4af62f1715480ec4b'),(16373770529,916341,'e364b47b6ff812857a1f701ebb3a0a7730c5e465c9d1ed1c6bb1f905abc0b3e6'),(16373238565,860193,'ba1f8495506a7b45c8b6e82db673fd4591afb7433de313a8cc30d634a0114dc3'),(16372668763,893098,'e5a633fdd36aade18f52ff14b8eada9e64df907303b129e92547556c33c5f5cf')]

def bin_iou(x):return 0 if x<.1 else 1 if x<.3 else 2 if x<.4 else 3 if x<.5 else 4

def fp_labels(row,pred):
 used=set();out=[]
 for span in pred:
  cand=[(v.p4_iou((span['start'],span['end']),(g['start'],g['end'])),-i,i) for i,g in enumerate(row['spans']) if i not in used]
  if cand and max(cand)[0]>=.5:used.add(max(cand)[2]);out.append(False)
  else:out.append(True)
 return out

def run():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 cfg=v.regular_bytes(v.ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);assert v.reader.sha(cfg)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9';specs=v.reader.strict_json(cfg)['profiles']['frozen-TV0-e6'];rows=[];all_ids=set()
 for f,binding in enumerate(v.prior.committed_bindings()[:5]):
  chain=v.reader.strict_json(v.p4_member(binding,'executed-DAG.json'));ids=v.row_order(v.p4_member(binding,'own-C/C-row-order.json'));assert ids==chain['C_calibration_ids'] and not set(ids)&set(chain['outer_target_ids']) and not(all_ids&set(ids));all_ids.update(ids)
  name=f'folds/{f}/original-frozen-policy.json';raw,_=v.reader.read_bound(v.prior.committed_bindings()[5],(name,));op=v.reader.strict_json(raw[name]);policy={k:op[k] for k in ('threshold','decoder')};gold=h.subset_gold(ids)
  spec=specs[str(f)];body=json.loads(v.p4_member(h.bind(spec['emissions_artifact']),spec['emissions_file']));source={i:body[spec['score_source']][i] for i in ids};del body
  # GBM+small bound independent W5 source; load only same-fold C rows.
  aid,size,digest=GBM[f];g=v.reader.Binding(48482146980,'f6218dc4089d512fb0ca5499ce698ff84be94a30',aid,f'v7-wave5-gbm-small-outer-{f}',size,digest)
  gchain=v.reader.strict_json(v.p4_member(g,'executed-DAG.json'));assert gchain['C_calibration_ids']==ids and gchain['outer_target_ids']==chain['outer_target_ids']
  gp=v.reader.strict_json(v.p4_member(g,'C-selected-policies.json'))['gbm-small__fpr_budget'];mixed=json.loads(v.p4_member(g,'C-T-emissions.json'));gbm={i:mixed['gbm-small'][i] for i in ids};del mixed
  s={'fold':f,'pairs':len(ids),'baseline':[0]*7,'fp_bins':[0]*5,'positive_fp_bins':[0]*5,'empty_pairs':0,'empty_positive_pairs':0,'empty_gold_spans':0,'empty_gbm_emits':0,'empty_gbm_counts':[0]*7,'threshold_fn':0,'threshold_within_002':0,'threshold_distance_bins':[0]*5,'native_frozen_score_keys':None}
  for pid in ids:
   row=gold[pid];item=source[pid];assert set(item)>={'coordinates','probabilities'};s['native_frozen_score_keys']=sorted(item.keys());coords=item['coordinates'];probs=item['probabilities'];pred=v.p5_predict(row,coords,probs,policy);cnt=v.p5_counts(row,pred);s['baseline']=[a+b for a,b in zip(s['baseline'],cnt)]
   for span,isfp in zip(pred,fp_labels(row,pred)):
    if not isfp:continue
    best=max((v.p4_iou((span['start'],span['end']),(g['start'],g['end'])) for g in row['spans']),default=0.);j=bin_iou(best);s['fp_bins'][j]+=1
    if row['spans']:s['positive_fp_bins'][j]+=1
   if not pred:
    s['empty_pairs']+=1;s['empty_positive_pairs']+=bool(row['spans']);s['empty_gold_spans']+=len(row['spans']);out=decode_policy(row['model_output'],gbm[pid],gp);s['empty_gbm_emits']+=bool(out);z=v.p5_counts(row,out);s['empty_gbm_counts']=[a+b for a,b in zip(s['empty_gbm_counts'],z)]
   matched=v.p6_matched(row,pred)
   for j,span in enumerate(row['spans']):
    if j in matched or not pred:continue
    good=[probs[k] for k,c in enumerate(coords) if v.p4_iou(tuple(c),(span['start'],span['end']))>=.5]
    if good and all(q<policy['threshold'] for q in good):
     diff=policy['threshold']-max(good);s['threshold_fn']+=1;s['threshold_within_002']+=diff<=.020000000001
     ix=0 if diff<=.02+1e-12 else 1 if diff<=.05 else 2 if diff<=.1 else 3 if diff<=.2 else 4;s['threshold_distance_bins'][ix]+=1
  print('P24_C_FOLD',f,'pairs',len(ids),flush=True);rows.append(s)
 sums={}
 for key in ('pairs','empty_pairs','empty_positive_pairs','empty_gold_spans','empty_gbm_emits','threshold_fn','threshold_within_002'):sums[key]=sum(r[key] for r in rows)
 for key in ('baseline','fp_bins','positive_fp_bins','empty_gbm_counts','threshold_distance_bins'):sums[key]=[sum(r[key][i] for r in rows) for i in range(len(rows[0][key]))]
 assert sums['pairs']==551 and len(all_ids)==551 and sums['baseline']==[68,93,145,4067,4463,3329,8977] and sums['threshold_fn']==33 and sums['empty_gold_spans']==110 and sum(sums['fp_bins'])==93 and sum(sums['positive_fp_bins'])==27
 tp,fp=sums['empty_gbm_counts'][:2];out={'scope':'P24 own-C only, adaptive, no T/VAL/held, no fit','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'folds':rows,'pooled':sums,'gate_A':sum(sums['fp_bins'][2:4])>=4,'gate_B':None,'gate_C_GBM':tp>=10 and fp<=tp,'native_token_probabilities':'unavailable: frozen source is native span scorer, no token-probabilities field','other_systems':'P9/P16a/P17 own-C per-pair scored predictions/heads not in aggregate reports; no fit permitted; N/A pending source audit'}
 Path('out').mkdir(exist_ok=True);Path('out/p24-c-gates.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 try:run()
 except Exception as exc:
  Path('out').mkdir(exist_ok=True);Path('out/p24-phase.json').write_text(json.dumps({'error':type(exc).__name__,'message':str(exc)[:300]}));print('P24_FAILED',type(exc).__name__,flush=True);sys.exit(1)
