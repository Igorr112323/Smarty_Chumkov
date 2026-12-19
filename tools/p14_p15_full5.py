"""P14 and conditional P15, C-first TRAIN FULL5; aggregate-only output."""
import json, os, sys, time, math
from pathlib import Path
import v7_ac_collect as v
import p11_teacher_full5 as p
import p12_p13_full5 as prev
from spanver.claims import candidate_spans
from spanver.precision import Context
from spanver.v7_token_labels import probability_spans
from spanver.module import sentence_spans

PHASE='initial'
NAMES=('frozen-TV0-e6','GBM-plus-small-fusion-FULL5')

def subset_gold(ids):
 # Standard decoding only; strict_json's parse_constant callback would inspect
 # non-selected numeric values before filtering in the mixed gold member.
 raw=v.p4_member(p.GOLD,'registry/gold-qc.json')
 assert v.reader.sha(raw)=='346d4bfa93d94db9c3731670c522e11347ffb627a9413a3fa300e365466286d9'
 payload=json.loads(raw);wanted=set(ids)
 selected={r['pair_id']:r for r in payload['items'] if r['pair_id'] in wanted}
 del payload,raw
 assert set(selected)==wanted
 return selected

def bind(info):
 a=info['artifact'];return v.reader.Binding(info['run_id'],info['head_sha'],a['id'],a['name'],a['size_in_bytes'],a['digest'].removeprefix('sha256:'))

def load_inputs(b,spec,ids):
 # Parse mixed object then select only current IDs, no data-dependent inspection of other values.
 mixed=json.loads(v.p4_member(bind(spec['emissions_artifact']),spec['emissions_file']))
 native={i:mixed[spec['score_source']][i] for i in ids}
 token={i:mixed['stack_token_inner_OOF'][i] for i in ids};del mixed
 mixed=json.loads(v.p4_member(b,'C-T-gate-probabilities.json'));gate={i:mixed[i] for i in ids};del mixed
 for pid in ids:
  s=native[pid]; t=token[pid]
  assert len(s['coordinates'])==len(s['probabilities']) and len(t['offsets'])==len(t['probabilities'])
  assert all(math.isfinite(float(x)) and 0<=x<=1 for x in [*s['probabilities'],*t['probabilities'],gate[pid]])
 return native,token,gate

def token_cut(spec):
 policies=v.reader.strict_json(v.p4_member(bind(spec['policy_artifact']),'C-selected-policies.json'))
 cut=policies['stack_token_inner_OOF__fpr_budget']['threshold']
 assert cut is None or 0<=cut<=1
 return None if not cut else cut*.5

def iou(a,b):return v.p4_iou(a,b)
def overlap(a,items):return any(iou(a,b)>=.5 for b in items)

def components(row,native,token,gate,cut):
 text=row['model_output'];ctx=Context(text,row['document_text'],{'logical_evidence':True})
 lex=[]
 for a,b,fragment in candidate_spans(text):
  ev=ctx.analyse({'start':a,'end':b,'text':fragment})
  if ev['explicit_kind'] or (ev['family']=='number' and not ev['supported_numbers']) or ev['missing_entities'] or (ev['content_words']>=2 and ev['aligned_content_recall']<.5):lex.append((a,b))
 if cut is None:runs=[]
 else:
  n=len(token['offsets']);runs=[(x['start'],x['end']) for x in probability_spans(text,token['offsets'],[1]*n,[1]*n,token['probabilities'],threshold=cut)]
 native_coords=[tuple(map(int,x)) for x in native['coordinates']]
 positive=[co for co,s in zip(native_coords,native['probabilities']) if s>=.5]
 assert all(0<=a<=b<len(text) for a,b in native_coords)
 return lex,runs,native_coords,positive,float(gate)>=.5

def p14(row,native,token,gate,cut):
 lex,runs,coords,pos,g=components(row,native,token,gate,cut)
 union=sorted(set(lex+runs+coords))
 scores=[(overlap(c,lex)+overlap(c,runs)+overlap(c,pos)+g)/4 for c in union]
 return [list(x) for x in union],scores,len(set(lex+runs)-set(coords))

def windows(row):
 text=row['model_output'];sent=sentence_spans(text);out=set()
 for i,(a,b) in enumerate(sent):
  for n in (1,2,3):
   if i+n<=len(sent):out.add((a,sent[i+n-1][1]))
 for a,b,frag in candidate_spans(text):
  if len(sentence_spans(frag))<=3:out.add((a,b))
 return sorted(out)

def p15(row,native,token,gate,cut,teacher):
 _,runs,_,pos,g=components(row,native,token,gate,cut);co=windows(row)
 t=teacher.score(row,co)
 return [list(x) for x in co],[(overlap(c,runs)+overlap(c,pos)+g+(s>=.5))/4 for c,s in zip(co,t)],0

def choose(rows,scored):
 best=None
 for idx,threshold in enumerate((0.,.25,.5,.75,1.,None)):
  policy={'threshold':threshold,'decoder':v.CONFIGS[0]};total=[0]*7
  for row in rows:
   co,score,_=scored[row['pair_id']];c=v.p5_counts(row,v.p5_predict(row,co,score,policy));total=[x+y for x,y in zip(total,c)]
  f,r=v.prior.rates(total);key=(f,-r,threshold is None,-idx)
  if r<=.4 and (best is None or key>best[0]):best=(key,policy,total,idx)
 assert best is not None
 return best[1:]

def stats(gold,pred,ids):
 counts=[v.p5_counts(gold[i],pred[i]) for i in ids];total=[sum(c[j] for c in counts) for j in range(7)]
 pair=[sum(bool(gold[i]['spans']) and bool(pred[i]) for i in ids),sum(not gold[i]['spans'] and bool(pred[i]) for i in ids),sum(bool(gold[i]['spans']) and not pred[i] for i in ids),sum(not gold[i]['spans'] and not pred[i] for i in ids)]
 f,r=v.prior.rates(total);return {'counts':total,'pair_counts':pair,'span_f1':f,'token_fpr':r}

def wave(name,plan,controls,teacher=None):
 global PHASE
 pre=[];choices=[]
 for fold,(b,spec,c,t) in enumerate(plan):
  PHASE=name+'_C_'+str(fold);gold=subset_gold(c);native,token,gate=load_inputs(b,spec,c);cut=token_cut(spec)
  scored={i:(p14(gold[i],native[i],token[i],gate[i],cut) if name=='P14' else p15(gold[i],native[i],token[i],gate[i],cut,teacher)) for i in c}
  policy,counts,idx=choose([gold[i] for i in c],scored)
  choices.append({'fold':fold,'policy':policy,'grid_index':idx,'C_counts':counts,'token_run_threshold':cut,'new_coordinates_C':sum(x[2] for x in scored.values())});pre.append((policy,cut));del gold,native,token,gate,scored
 # all own-C decisions fixed prior to T access
 folds=[]
 for fold,((b,spec,c,t),(policy,cut)) in enumerate(zip(plan,pre)):
  PHASE=name+'_T_'+str(fold);gold=subset_gold(t);native,token,gate=load_inputs(b,spec,t)
  scored={i:(p14(gold[i],native[i],token[i],gate[i],cut) if name=='P14' else p15(gold[i],native[i],token[i],gate[i],cut,teacher)) for i in t}
  pred={i:v.p5_predict(gold[i],scored[i][0],scored[i][1],policy) for i in t}
  arms={name:stats(gold,pred,t)}
  for control in NAMES:arms[control]=stats(gold,{i:controls[control][i] for i in t},t)
  folds.append({'fold':fold,'pairs':len(t),'arms':arms,'new_coordinates_T':sum(x[2] for x in scored.values())});del gold,native,token,gate,scored,pred
 pooled={}
 for arm in (name,*NAMES):
  counts=[sum(x['arms'][arm]['counts'][j] for x in folds) for j in range(7)];pair=[sum(x['arms'][arm]['pair_counts'][j] for x in folds) for j in range(4)];f,r=v.prior.rates(counts);pooled[arm]={'counts':counts,'pair_counts':pair,'span_f1':f,'token_fpr':r}
 assert sum(x['pairs'] for x in folds)==551 and sum(pooled[name]['counts'][j] for j in (0,2))==213
 assert pooled[NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[NAMES[1]]['counts'][:3]==[70,99,143]
 diff={control:{'span_f1_delta':pooled[name]['span_f1']-pooled[control]['span_f1'],'token_fpr_delta':pooled[name]['token_fpr']-pooled[control]['token_fpr']} for control in NAMES}
 return {'folds':folds,'pooled':pooled,'selected_C_policies':choices,'paired_point_differences':diff}

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 started=time.monotonic();cfg=v.regular_bytes(v.ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);assert v.reader.sha(cfg)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9';specs=v.reader.strict_json(cfg)['profiles']['frozen-TV0-e6'];plan=[]
 for fold,b in enumerate(v.prior.committed_bindings()[:5]):
  chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));c=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));a=chain['A_fit_ids'];t=chain['outer_target_ids'];assert c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and set(chain['refit_A']['predict_ids'])==set(c)|set(t) and len(set(a)|set(c)|set(t))==551;plan.append((b,specs[str(fold)],c,t))
 # Controls loaded only after five C selections: wave requires deferred loader.
 # Predictions are a mixed-T payload, thus do not deserialize before C.
 controls=DeferredControls();res=wave('P14',plan,controls);q=res['pooled']['P14'];passed=q['span_f1']>.372 and q['token_fpr']<=.4
 out={'scope':'P14 P15 TRAIN FULL5 adaptive development, no VAL/held','head_sha':os.environ['GITHUB_SHA'],'run_id':int(os.environ['GITHUB_RUN_ID']),'P14':res,'P14_gate_passed':passed,'P15':None}
 # Persist P14 aggregate if teacher provisioning or P15 fails.
 path=Path('out/p14-p15-full5.json');path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(out,sort_keys=True,separators=(',',':')))
 if not passed:
  PHASE='P15_teacher';teacher=p.Teacher();out['P15']=wave('P15',plan,controls,teacher)
 out['elapsed_seconds']=round(time.monotonic()-started,2);path.write_text(json.dumps(out,sort_keys=True,separators=(',',':')));PHASE='complete'

class DeferredControls:
 def __init__(self):self.value=None
 def __getitem__(self,key):
  if self.value is None:self.value=v.reader.strict_json(v.p4_member(p.CTRL,'OOF-predictions.json'))
  return self.value[key]

if __name__=='__main__':
 try:run()
 except Exception as exc:
  print('P14_P15_FAILED_PHASE='+PHASE+' exception='+type(exc).__name__,flush=True);sys.exit(1)
