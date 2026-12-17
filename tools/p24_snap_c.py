"""P24 A input-only word boundary repair: own-C only, no fit/no T."""
import json,os,re,sys
from pathlib import Path
import v7_ac_collect as v
import p14_p15_full5 as h

def snap(row,pred,mode):
 if mode=='identity':return [dict(x) for x in pred]
 words=[(m.start(),m.end()-1) for m in re.finditer(r'\S+',row['model_output'])];out=[]
 for span in pred:
  a,b=span['start'],span['end'];inside=[(x,y) for x,y in words if (x<=b and y>=a) if mode=='expand' or (a<=x and y<=b)]
  if inside:a,b=inside[0][0],inside[-1][1]
  out.append({'start':a,'end':b})
 return out

def run():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1'
 cfg=v.regular_bytes(v.ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);assert v.reader.sha(cfg)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9';specs=v.reader.strict_json(cfg)['profiles']['frozen-TV0-e6'];folds=[]
 for f,b in enumerate(v.prior.committed_bindings()[:5]):
  chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));ids=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));assert chain['C_calibration_ids']==ids and not set(ids)&set(chain['outer_target_ids']);gold=h.subset_gold(ids)
  name=f'folds/{f}/original-frozen-policy.json';meta,_=v.reader.read_bound(v.prior.committed_bindings()[5],(name,));op=v.reader.strict_json(meta[name]);policy={k:op[k] for k in ('threshold','decoder')};spec=specs[str(f)];mixed=json.loads(v.p4_member(h.bind(spec['emissions_artifact']),spec['emissions_file']));source={i:mixed[spec['score_source']][i] for i in ids};del mixed
  values={mode:{'counts':[0]*7,'changed_spans':0} for mode in ('identity','expand','shrink')}
  for pid in ids:
   row=gold[pid];item=source[pid];pred=v.p5_predict(row,item['coordinates'],item['probabilities'],policy)
   for mode,entry in values.items():
    out=snap(row,pred,mode);entry['changed_spans']+=sum((a['start'],a['end'])!=(b['start'],b['end']) for a,b in zip(pred,out));counts=v.p5_counts(row,out);entry['counts']=[a+b for a,b in zip(entry['counts'],counts)]
  best=None
  for index,mode in enumerate(('identity','expand','shrink')):
   entry=values[mode];f1,fpr=v.prior.rates(entry['counts']);entry['span_f1']=f1;entry['token_fpr']=fpr;key=(f1,-fpr,mode=='identity',-index)
   if fpr<=.4 and (best is None or key>best[0]):best=(key,mode)
  assert best is not None;folds.append({'fold':f,'pairs':len(ids),'choices':values,'selected':best[1]});print('P24_SNAP_C',f,flush=True)
 pooled={}
 for mode in ('identity','expand','shrink','selected'):
  entries=[f['choices'][f['selected'] if mode=='selected' else mode] for f in folds];counts=[sum(x['counts'][j] for x in entries) for j in range(7)];f1,fpr=v.prior.rates(counts);pooled[mode]={'counts':counts,'span_f1':f1,'token_fpr':fpr,'changed_spans':sum(x['changed_spans'] for x in entries)}
 assert pooled['identity']['counts']==[68,93,145,4067,4463,3329,8977]
 result={'run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'scope':'P24 boundary-snap own-C only adaptive, no T','folds':folds,'pooled':pooled};Path('out').mkdir(exist_ok=True);Path('out/p24-snap-c.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 try:run()
 except Exception as exc:
  Path('out').mkdir(exist_ok=True);Path('out/p24-snap-phase.json').write_text(json.dumps({'error':type(exc).__name__}));print('P24_SNAP_FAILED',type(exc).__name__,flush=True);sys.exit(1)
