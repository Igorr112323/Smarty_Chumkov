"""Pre-registered P12 sentence candidates / P13 teacher residual, TRAIN only."""
import json, os, re, sys, time
from pathlib import Path
import numpy as np
import v7_ac_collect as v
import p11_teacher_full5 as p

PHASE='initial'
def sentences(row):
 answer=row['model_output'];out=[]
 for m in re.finditer(r'[^.!?\n]+(?:[.!?]+|$)',answer):
  x=m.group();a=m.start()+len(x)-len(x.lstrip());b=m.start()+len(x.rstrip())-1
  if a<=b:out.append([a,b])
 return out

def binding(spec):
 src=spec['emissions_artifact'];a=src['artifact']
 return v.reader.Binding(src['run_id'],src['head_sha'],a['id'],a['name'],a['size_in_bytes'],a['digest'].removeprefix('sha256:'))

def source_subset(eb,spec,ids):
 mixed=json.loads(v.p4_member(eb,spec['emissions_file'])); source=mixed[spec['score_source']]; filtered={pid:source[pid] for pid in ids};del mixed,source
 for item in filtered.values():
  assert all(np.isfinite(x) and 0<=x<=1 for x in item['probabilities'])
 return filtered

def mixed_score(probs,nli,beta):
 z=np.clip(np.asarray(probs),1e-6,1-1e-6);return np.exp(-np.logaddexp(0.,-(np.log(z/(1-z))+beta*(nli-.5)))).tolist()

def choose13(rows, features, source, nli):
 best=None;index=0
 for beta in (0.,.5,1.,2.):
  cached=[]
  for row in rows:
   pid=row['pair_id'];_,coords=features[pid];item=source[pid];assert coords==item['coordinates']
   scores=mixed_score(item['probabilities'],nli[pid],beta);one=v.p5_predict(row,coords,scores,{'threshold':0.,'decoder':v.CONFIGS[0]})
   top=max((scores[i] for i,c in enumerate(coords) if one and c==[one[0]['start'],one[0]['end']]),default=-1.)
   cached.append((top,v.p5_counts(row,one),v.p5_counts(row,[])))
  for threshold in [i/100 for i in range(101)]+[None]:
   total=[0]*7
   for val,yes,no in cached:
    count=yes if threshold is not None and val>=threshold else no
    total=[x+y for x,y in zip(total,count)]
   f1,fpr=v.prior.rates(total);key=(f1,-beta,-fpr,threshold is None,-index)
   if fpr<=.4 and (best is None or key>best[0]):best=(key,beta,threshold,total,index)
   index+=1
 assert best is not None
 return best[1:]

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 raw=v.regular_bytes(v.ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);assert v.reader.sha(raw)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9';config=v.reader.strict_json(raw)['profiles']['frozen-TV0-e6']
 PHASE='teacher_load';teacher=p.Teacher();pre=[];choices=[];started=time.monotonic()
 for fold,b in enumerate(v.prior.committed_bindings()[:5]):
  PHASE='C_fold_'+str(fold);c=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));a=chain['A_fit_ids'];t=chain['outer_target_ids'];ct=chain['refit_A']['predict_ids']
  assert c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and set(ct)==set(c)|set(t) and len(set(a)|set(c)|set(t))==551
  gold=p.subset_gold(c);features=p.pair_features(b,ct,c);spec=config[str(fold)];eb=binding(spec);source=source_subset(eb,spec,c)
  by12={};nli={}
  for pid in c:
   co=sentences(gold[pid]);by12[pid]=(co,teacher.score(gold[pid],co).tolist());nli[pid]=teacher.score(gold[pid],features[pid][1])
  policy,counts,idx=v.p8_choose([gold[pid] for pid in c],by12)
  beta,threshold,cnt,index=choose13([gold[pid] for pid in c],features,source,nli)
  choices.extend([{'fold':fold,'arm':'P12','threshold':policy['threshold'],'C_counts':counts,'grid_index':idx}, {'fold':fold,'arm':'P13','beta':beta,'threshold':threshold,'C_counts':cnt,'grid_index':index}]);pre.append((b,t,ct,spec,eb,policy,beta,threshold));del gold,features,source,by12,nli
 PHASE='after_all_C_frozen'; controls=v.reader.strict_json(v.p4_member(p.CTRL,'OOF-predictions.json'));names=('frozen-TV0-e6','GBM-plus-small-fusion-FULL5');folds=[]
 for fold,(b,t,ct,spec,eb,policy,beta,threshold) in enumerate(pre):
  PHASE='T_fold_'+str(fold);gold=p.subset_gold(t);features=p.pair_features(b,ct,t);source=source_subset(eb,spec,t);pred={'P12':{},'P13':{}}
  for pid in t:
   co=sentences(gold[pid]);pred['P12'][pid]=v.p5_predict(gold[pid],co,teacher.score(gold[pid],co).tolist(),policy)
   _,coords=features[pid];item=source[pid];assert coords==item['coordinates'];scores=mixed_score(item['probabilities'],teacher.score(gold[pid],coords),beta)
   pred['P13'][pid]=v.p5_predict(gold[pid],coords,scores,{'threshold':threshold,'decoder':v.CONFIGS[0]})
  pred.update({name:{pid:controls[name][pid] for pid in t} for name in names});values={}
  for name,outputs in pred.items():
   arr=[v.p5_counts(gold[pid],outputs[pid]) for pid in t];total=[sum(x[i] for x in arr) for i in range(7)]
   pair=[sum(bool(gold[pid]['spans']) and bool(outputs[pid]) for pid in t),sum(not gold[pid]['spans'] and bool(outputs[pid]) for pid in t),sum(bool(gold[pid]['spans']) and not outputs[pid] for pid in t),sum(not gold[pid]['spans'] and not outputs[pid] for pid in t)]
   f1,fpr=v.prior.rates(total);values[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
  folds.append({'fold':fold,'pairs':len(t),'arms':values});del gold,features,source,pred
 pooled={}
 for name in ('P12','P13',*names):
  total=[sum(r['arms'][name]['counts'][i] for r in folds) for i in range(7)];pair=[sum(r['arms'][name]['pair_counts'][i] for r in folds) for i in range(4)];f1,fpr=v.prior.rates(total);pooled[name]={'counts':total,'pair_counts':pair,'span_f1':f1,'token_fpr':fpr}
 assert sum(r['pairs'] for r in folds)==551 and all(sum(pooled[k]['counts'][i] for i in (0,2))==213 for k in ('P12','P13')) and pooled[names[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[names[1]]['counts'][:3]==[70,99,143]
 diff={arm:{name:{'span_f1_delta':pooled[arm]['span_f1']-pooled[name]['span_f1'],'token_fpr_delta':pooled[arm]['token_fpr']-pooled[name]['token_fpr']} for name in names} for arm in ('P12','P13')}
 out={'scope':'P12 P13 TRAIN FULL5 adaptive development no VAL/held','head_sha':os.environ['GITHUB_SHA'],'run_id':int(os.environ['GITHUB_RUN_ID']),'folds':folds,'pooled':pooled,'paired_point_differences':diff,'selected_C_policies':choices,'fits':0,'elapsed_seconds':round(time.monotonic()-started,2),'unique_teacher_pairs':len(teacher.cache)}
 Path('out/p12-p13-full5.json').parent.mkdir(parents=True,exist_ok=True);Path('out/p12-p13-full5.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')));PHASE='complete'

if __name__=='__main__':
 try:run()
 except Exception:
  print('P12_P13_FAILED_PHASE='+PHASE,flush=True);sys.exit(1)
