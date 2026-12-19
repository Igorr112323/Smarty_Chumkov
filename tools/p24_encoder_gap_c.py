"""Export user-authorized exact frozen upstream encoder own-C scores; C-only gap diagnostics."""
import gzip,json,math,os,re,sys
from pathlib import Path
import v7_ac_collect as v
import p14_p15_full5 as h
from spanver.v7_decoding import _word_scores

def decode(row,item,threshold,gap):
 if threshold is None:return []
 offsets,probs=_word_scores(row['model_output'],item);assert len(offsets)==len(probs)
 active=[i for i,p in enumerate(probs) if p>=threshold];out=[]
 for i in active:
  a,b=offsets[i]
  if out and i-out[-1][2]-1<=gap:out[-1]=(out[-1][0],b-1,i)
  else:out.append((a,b-1,i))
 return [{'start':a,'end':b} for a,b,_ in out]

def run():
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 raw=v.regular_bytes(v.ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);assert v.reader.sha(raw)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9';specs=v.reader.strict_json(raw)['profiles']['frozen-TV0-e6'];folds=[];export=[];allids=set()
 for f,b in enumerate(v.prior.committed_bindings()[:5]):
  chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));ids=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));assert chain['C_calibration_ids']==ids and not(set(ids)&set(chain['outer_target_ids'])) and not(allids&set(ids));allids.update(ids);gold=h.subset_gold(ids);spec=specs[str(f)];source_binding=h.bind(spec['emissions_artifact'])
  body=json.loads(v.p4_member(source_binding,spec['emissions_file']));token={i:body['DL'][i] for i in ids};del body
  policies=v.reader.strict_json(v.p4_member(h.bind(spec['policy_artifact']),'C-selected-policies.json'));policy=policies['DL__fpr_budget'];threshold=policy['threshold'];assert threshold is None or 0<=threshold<=1
  counts={str(k):[0]*7 for k in range(4)}
  for pid in ids:
   item=token[pid];offs=item['offsets'];scores=item['probabilities'];assert len(offs)==len(scores) and all(math.isfinite(float(x)) and 0<=x<=1 for x in scores)
   export.append({'fold':f,'pair_id':pid,'offsets':offs,'probabilities':scores})
   for k in range(4):
    c=v.p5_counts(gold[pid],decode(gold[pid],item,threshold,k));counts[str(k)]=[a+b for a,b in zip(counts[str(k)],c)]
  folds.append({'fold':f,'pairs':len(ids),'DL_threshold':threshold,'source_artifact_id':source_binding.artifact_id,'source_artifact_sha256':source_binding.digest,'counts':counts});print('P24_ENCODER_C',f,flush=True)
 assert len(allids)==551 and len(export)==551
 results={}
 for k in range(4):
  counts=[sum(f['counts'][str(k)][j] for f in folds) for j in range(7)];f1,fpr=v.prior.rates(counts);results[str(k)]={'counts':counts,'span_f1':f1,'token_fpr':fpr}
 payload={'schema':'p24-frozen-upstream-encoder-own-c-v1','source':'W3 DL arm = frozen refit-A encoder, not native meta output','records':export,'fold_bindings':[{k:f[k] for k in ('fold','source_artifact_id','source_artifact_sha256')} for f in folds]}
 dest=Path('out/p24-frozen-upstream-encoder-own-c.json.gz');dest.parent.mkdir(exist_ok=True)
 with dest.open('wb') as raw:
  with gzip.GzipFile(filename='',mode='wb',fileobj=raw,mtime=0) as z:z.write(json.dumps(payload,ensure_ascii=True,sort_keys=True,separators=(',',':')).encode())
 x={'scope':'P24 own-C only; frozen upstream encoder not final native meta','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'folds':folds,'pooled':results,'baseline_C_span_f1':68/187,'baseline_C_token_fpr':4463/13440,'gate_B_upstream':any(results[str(k)]['span_f1']>68/187 and results[str(k)]['token_fpr']<=.4 for k in (1,2,3))}
 Path('out/p24-encoder-gap-c.json').write_text(json.dumps(x,sort_keys=True,separators=(',',':')))
if __name__=='__main__':
 try:run()
 except Exception as exc:
  Path('out').mkdir(exist_ok=True);Path('out/p24-encoder-phase.json').write_text(json.dumps({'error':type(exc).__name__,'detail':str(exc)[:250]}));print('P24_ENCODER_FAILED',type(exc).__name__,flush=True);sys.exit(1)
