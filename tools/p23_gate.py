"""P23 C-only frozen-output complementarity gate, source-bound signals."""
import json,os,sys
from pathlib import Path
import numpy as np
import p19_batched_full5 as p19
import p20_sharded_full5 as p20
import p11_teacher_full5 as p11
import p14_p15_full5 as h
import v7_ac_collect as v

SIGNALS=('p19b','p20','p11_teacher','p9_grounded')

def labels(row,pred):
 used=set();out=[]
 for span in pred:
  cand=[(v.p4_iou((span['start'],span['end']),(g['start'],g['end'])),-i,i) for i,g in enumerate(row['spans']) if i not in used]
  if cand and max(cand)[0]>=.5:used.add(max(cand)[2]);out.append(1)
  else:out.append(0)
 return out

def part(fold,shard):
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 c,t,spec=p19.setup(fold);binding=v.prior.committed_bindings()[fold];chain=v.reader.strict_json(v.p4_member(binding,'executed-DAG.json'));a=chain['A_fit_ids'];assert not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t));ids=c[shard::8]
 name='folds/'+str(fold)+'/original-frozen-policy.json';raw,_=v.reader.read_bound(v.prior.committed_bindings()[5],(name,));pol=v.reader.strict_json(raw[name]);policy={k:pol[k] for k in ('threshold','decoder')}
 gold=h.subset_gold(a+ids);matrix=v.npz_arrays(v.p4_member(binding,'A-inner-matrix.npz'),p11.AK);assert a==v.row_order(v.p4_member(binding,'A-pair-order.json'));head=v.p9_fit(matrix,a,gold);del matrix
 feats=p11.pair_features(binding,chain['refit_A']['predict_ids'],ids);native=p19.sources(spec,ids);teacher=p11.Teacher();model=p19.provision();records=[];stats={'fold':fold,'shard':shard,'pairs':len(ids),'emitted_pairs':0,'invalid_p19':0,'p20_retries':0,'p20_fallbacks':0,'p20_too_long':0}
 for pid in ids:
  row=gold[pid];data=native[pid];pred=v.p5_predict(row,data['coordinates'],data['probabilities'],policy)
  if not pred:continue
  stats['emitted_pairs']+=1;labs=labels(row,pred);co=[(x['start'],x['end']) for x in pred];tc=teacher.score(row,co);pg=v.p9_score(row,*feats[pid],head)
  judged,risks,invalid,_=p19.judge(model,row,data);stats['invalid_p19']+=int(invalid);lookup=dict(zip(judged,risks))
  votes,n,retries,too_long,fallback=p20.infer(model,row);stats['p20_retries']+=retries;stats['p20_fallbacks']+=fallback;stats['p20_too_long']+=too_long
  for j,candidate in enumerate(co):
   vals=[count/n for (xy,count) in votes if n and v.p4_iou(candidate,xy)>=.5];score=max(vals,default=0.0) if n else None
   records.append({'label':labs[j],'p19b':lookup.get(candidate),'p20':score,'p11_teacher':float(tc[j]),'p9_grounded':float(pg)})
  print('P23_PROGRESS',fold,shard,stats['emitted_pairs'],flush=True)
 Path('out/p23').mkdir(parents=True,exist_ok=True);Path(f'out/p23/C-{fold}-{shard}.json').write_text(json.dumps({'stats':stats,'records':records},sort_keys=True,separators=(',',':')))

def auc(pairs):
 vals=sorted(pairs,key=lambda x:x[1]);pos=sum(x[0] for x in vals);neg=len(vals)-pos
 if not pos or not neg:return None
 total=0.;i=0
 while i<len(vals):
  j=i+1
  while j<len(vals) and vals[j][1]==vals[i][1]:j+=1
  total+=sum(x[0] for x in vals[i:j])*(i+1+j)/2;i=j
 return (total-pos*(pos+1)/2)/(pos*neg)

def aggregate():
 data=[json.loads(Path(f'out/p23/C-{f}-{s}.json').read_text()) for f in range(5) for s in range(8)];out=[];allrec=[]
 for f in range(5):
  shards=[x for x in data if x['stats']['fold']==f];rec=[r for x in shards for r in x['records']];allrec+=rec;d={'fold':f,'candidates':len(rec),'tp':sum(r['label'] for r in rec),'fp':sum(not r['label'] for r in rec),'signals':{}}
  for n in SIGNALS:
   p=[(r['label'],r[n]) for r in rec if r[n] is not None];d['signals'][n]={'auc':auc(p),'covered':len(p),'tp':sum(x[0] for x in p),'fp':sum(not x[0] for x in p)}
  out.append(d)
 pooled={'candidates':len(allrec),'tp':sum(r['label'] for r in allrec),'fp':sum(not r['label'] for r in allrec),'signals':{}}
 for n in SIGNALS:
  p=[(r['label'],r[n]) for r in allrec if r[n] is not None];pooled['signals'][n]={'auc':auc(p),'covered':len(p),'tp':sum(x[0] for x in p),'fp':sum(not x[0] for x in p)}
 assert all(pooled['signals'][n]['auc'] is not None for n in SIGNALS), 'undefined signal AUC: technical fail'
 result={'scope':'P23 C-only frozen output complementarity adaptive development','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'folds':out,'pooled':pooled,'gate_passed':any(pooled['signals'][n]['auc']>=.60 for n in SIGNALS),'stats':{k:sum(x['stats'][k] for x in data) for k in ('pairs','emitted_pairs','invalid_p19','p20_retries','p20_fallbacks','p20_too_long')}}
 Path('out/p23-gate.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 if sys.argv[1]=='aggregate':aggregate()
 else:part(int(sys.argv[1]),int(sys.argv[2]))
