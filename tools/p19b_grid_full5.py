"""Sharded dense-grid P19b. Original P19 model/inputs; all C then T."""
import json,os,sys
from pathlib import Path
import p19_batched_full5 as p
import p14_p15_full5 as h
import p11_teacher_full5 as teacher
import v7_ac_collect as v
GRID=[i/20 for i in range(21)]+[None]

def part(stage,fold,shard):
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
 c,t,spec=p.setup(fold)
 if stage=='T':policy=json.loads(Path(f'out/p19bgrid/policy-{fold}.json').read_text());assert policy['fold']==fold
 ids=(c if stage=='C' else t)[shard::8];gold=h.subset_gold(ids);source=p.sources(spec,ids);model=p.provision();results={i:p.judge(model,gold[i],source[i]) for i in ids}
 out={'fold':fold,'shard':shard,'pairs':len(ids),'invalid':sum(x[2] for x in results.values()),'truncated':sum(x[3] for x in results.values())}
 if stage=='C':
  out['grid_counts']=[]
  for threshold in GRID:
   counts=[0]*7
   for i in ids:
    pred=p.predict(results[i][0],results[i][1],threshold);counts=[a+b for a,b in zip(counts,v.p5_counts(gold[i],pred))]
   out['grid_counts'].append(counts)
 else:
  pred={i:p.predict(results[i][0],results[i][1],policy['threshold']) for i in ids};controls=v.reader.strict_json(v.p4_member(teacher.CTRL,'OOF-predictions.json'));out['policy']=policy;out['arms']={'P19b':h.stats(gold,pred,ids)}
  for n in h.NAMES:out['arms'][n]=h.stats(gold,{i:controls[n][i] for i in ids},ids)
 folder=Path('out/p19bgrid');folder.mkdir(parents=True,exist_ok=True);(folder/f'{stage}-{fold}-{shard}.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')))

def select():
 folder=Path('out/p19bgrid')
 for fold in range(5):
  shards=[json.loads((folder/f'C-{fold}-{s}.json').read_text()) for s in range(8)];best=None
  for idx,t in enumerate(GRID):
   counts=[sum(x['grid_counts'][idx][j] for x in shards) for j in range(7)];f,r=v.prior.rates(counts);key=(f,-r,t is None,-idx)
   if r<=.4 and (best is None or key>best[0]):best=(key,t,counts,idx)
  assert best is not None
  (folder/f'policy-{fold}.json').write_text(json.dumps({'fold':fold,'threshold':best[1],'C_counts':best[2],'grid_index':best[3],'C_pairs':sum(x['pairs'] for x in shards),'C_invalid':sum(x['invalid'] for x in shards)}))

def aggregate():
 folder=Path('out/p19bgrid');folds=[]
 for f in range(5):
  shards=[json.loads((folder/f'T-{f}-{s}.json').read_text()) for s in range(8)];assert all(x['policy']==shards[0]['policy'] for x in shards);arms={}
  for n in ('P19b',*h.NAMES):
   counts=[sum(x['arms'][n]['counts'][j] for x in shards) for j in range(7)];pair=[sum(x['arms'][n]['pair_counts'][j] for x in shards) for j in range(4)];f1,r=v.prior.rates(counts);arms[n]={'counts':counts,'pair_counts':pair,'span_f1':f1,'token_fpr':r}
  folds.append({'fold':f,'pairs':sum(x['pairs'] for x in shards),'policy':shards[0]['policy'],'invalid':sum(x['invalid'] for x in shards),'truncated':sum(x['truncated'] for x in shards),'arms':arms})
 pooled={}
 for n in ('P19b',*h.NAMES):
  counts=[sum(x['arms'][n]['counts'][j] for x in folds) for j in range(7)];pair=[sum(x['arms'][n]['pair_counts'][j] for x in folds) for j in range(4)];f1,r=v.prior.rates(counts);pooled[n]={'counts':counts,'pair_counts':pair,'span_f1':f1,'token_fpr':r}
 assert sum(x['pairs'] for x in folds)==551 and pooled['P19b']['counts'][0]+pooled['P19b']['counts'][2]==213 and pooled[h.NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[h.NAMES[1]]['counts'][:3]==[70,99,143]
 diff={n:{'span_f1_delta':pooled['P19b']['span_f1']-pooled[n]['span_f1'],'token_fpr_delta':pooled['P19b']['token_fpr']-pooled[n]['token_fpr']} for n in h.NAMES}
 Path('out/p19b-grid-full5.json').write_text(json.dumps({'scope':'P19b dense grid adaptive TRAIN FULL5','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'folds':folds,'pooled':pooled,'paired_point_differences':diff},sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 if sys.argv[1]=='select':select()
 elif sys.argv[1]=='aggregate':aggregate()
 else:part(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
