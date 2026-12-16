"""Registered P19: batched local seven-billion candidate judge, five C then T."""
import hashlib,json,math,os,re,sys,time
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download
from llama_cpp import Llama
import v7_ac_collect as v
import p11_teacher_full5 as p
import p14_p15_full5 as h
REPO='Qwen/Qwen2.5-7B-Instruct-GGUF';REV='bb5d59e06d9551d752d08b292a50eb208b07ab1f'
FILES=[('qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf',3993201344,'dfce12e3862a5283ccfb88221b48480e58745165de856439950d0f22590580db'),('qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf',689872288,'539cf93f78e887edea1c04e2d7d8cdaca9d01dae9c9025bcb8accbe29df3d72a')]
SYSTEM='Проверь каждый кандидат по документу. Верни только JSON-массив из 0 и 1: 0 если кандидат подтверждён документом, 1 если не подтверждён. Порядок как в списке.'
PHASE='initial'

def provision():
 info=HfApi().model_info(REPO,revision=REV);assert info.sha==REV and info.card_data.to_dict().get('license')=='apache-2.0';paths=[]
 for name,size,sha in FILES:
  path=Path(hf_hub_download(REPO,name,revision=REV));assert path.stat().st_size==size;d=hashlib.sha256()
  with path.open('rb') as f:
   for chunk in iter(lambda:f.read(1024*1024),b''):d.update(chunk)
  assert d.hexdigest()==sha;paths.append(path)
 return Llama(model_path=str(paths[0]),n_ctx=2048,n_threads=2,n_batch=256,verbose=False,seed=0)

def sources(spec,ids):
 mixed=json.loads(v.p4_member(h.bind(spec['emissions_artifact']),spec['emissions_file']));out={i:mixed[spec['score_source']][i] for i in ids};del mixed
 for item in out.values():assert len(item['coordinates'])==len(item['probabilities']) and all(math.isfinite(float(x)) and 0<=x<=1 for x in item['probabilities'])
 return out

def judge(model,row,item):
 text=row['model_output'];doc=row['document_text'];seen=set();coords=[]
 for co,score in sorted(zip(item['coordinates'],item['probabilities']),key=lambda z:(-z[1],z[0][0],z[0][1])):
  a,b=map(int,co);assert 0<=a<=b<len(text)
  if (a,b) in seen:continue
  seen.add((a,b));coords.append((a,b))
  if len(coords)==5:break
 if not coords:return [],[],False,False
 candidates=[text[a:b+1] for a,b in coords];encoded=json.dumps(candidates,ensure_ascii=False)
 def nt(s):return len(model.tokenize(s.encode('utf-8'),add_bos=False))
 def inputstr(k):return 'Документ: '+doc[:k]+'\nОтвет: '+text+'\nКандидаты: '+encoded
 if nt(SYSTEM)+nt(inputstr(0))+128>2048:return coords,[.5]*len(coords),True,True
 low,high=0,len(doc)
 while low<high:
  mid=(low+high+1)//2
  if nt(doc[:mid])<=640 and nt(SYSTEM)+nt(inputstr(mid))+128<=2048:low=mid
  else:high=mid-1
 prompt=[{'role':'system','content':SYSTEM},{'role':'user','content':inputstr(low)}]
 out=model.create_chat_completion(messages=prompt,temperature=0,max_tokens=64,seed=0);content=out['choices'][0]['message']['content'].strip()
 if content.startswith('```') and content.endswith('```'):
  content=re.sub(r'^```(?:json)?\s*','',content,flags=re.I);content=re.sub(r'\s*```$','',content)
 try:val=json.loads(content)
 except (TypeError,ValueError):val=None
 valid=type(val)==list and len(val)==len(coords) and all(type(x)==int and x in (0,1) for x in val)
 scores=[(.9 if x==1 else .1) for x in val] if valid else [.5]*len(coords)
 return coords,scores,not valid,low<len(doc)

def predict(coords,scores,threshold):
 if threshold is None:return []
 order=sorted(range(len(coords)),key=lambda i:(-scores[i],i))
 for i in order:
  if scores[i]>=threshold:return [{'start':coords[i][0],'end':coords[i][1]}]
 return []

def select(gold,ids,outputs):
 best=None
 for index,t in enumerate((.1,.5,.9,None)):
  total=[0]*7
  for pid in ids:
   co,scores,_,_=outputs[pid];counts=v.p5_counts(gold[pid],predict(co,scores,t));total=[a+b for a,b in zip(total,counts)]
  f,r=v.prior.rates(total);key=(f,-r,t is None,-index)
  if r<=.4 and (best is None or key>best[0]):best=(key,t,total,index)
 return best[1:]

def setup(fold):
 b=v.prior.committed_bindings()[fold];chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));a=chain['A_fit_ids'];c=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));t=chain['outer_target_ids'];assert c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and len(set(a)|set(c)|set(t))==551
 raw=v.regular_bytes(v.ROOT/'data/v7_parallel_product_sweep_plan.json',4*1024*1024);assert v.reader.sha(raw)=='c47006c8f288face9bad67e14b083b20488c50b8cecf5b508eecfcede66591d9';spec=v.reader.strict_json(raw)['profiles']['frozen-TV0-e6'][str(fold)];return c,t,spec

def fold_run(stage,fold):
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 started=time.monotonic();PHASE='metadata';c,t,spec=setup(fold)
 if stage=='T':policy=json.loads(Path('out/p19/calibration-'+str(fold)+'.json').read_text());assert policy['fold']==fold;threshold=policy['threshold']
 ids=c if stage=='C' else t;PHASE=stage+'_selected';gold=h.subset_gold(ids);source=sources(spec,ids);PHASE='model';model=provision();outputs={}
 for n,pid in enumerate(ids):
  PHASE=stage+'_inference';outputs[pid]=judge(model,gold[pid],source[pid])
  if (n+1)%20==0:print('P19_PROGRESS fold='+str(fold)+' stage='+stage+' pairs='+str(n+1),flush=True)
 truncated=sum(x[3] for x in outputs.values());invalid=sum(x[2] for x in outputs.values());outdir=Path('out/p19');outdir.mkdir(parents=True,exist_ok=True)
 if stage=='C':
  threshold,counts,index=select(gold,ids,outputs);result={'fold':fold,'threshold':threshold,'C_counts':counts,'grid_index':index,'C_truncated':truncated,'C_invalid':invalid}
  path=outdir/('calibration-'+str(fold)+'.json')
 else:
  PHASE='T_controls';controls=v.reader.strict_json(v.p4_member(p.CTRL,'OOF-predictions.json'));pred={pid:predict(outputs[pid][0],outputs[pid][1],threshold) for pid in ids};arms={'P19':h.stats(gold,pred,ids)}
  for name in h.NAMES:arms[name]=h.stats(gold,{i:controls[name][i] for i in ids},ids)
  result={'fold':fold,'pairs':len(ids),'arms':arms,'T_truncated':truncated,'T_invalid':invalid,'C_policy':policy,'elapsed_seconds':round(time.monotonic()-started,2)};path=outdir/('result-'+str(fold)+'.json')
 path.write_text(json.dumps(result,sort_keys=True,separators=(',',':')));PHASE='complete'

def aggregate():
 folds=[json.loads(Path('out/p19/result-'+str(i)+'.json').read_text()) for i in range(5)];pooled={}
 for name in ('P19',*h.NAMES):
  c=[sum(f['arms'][name]['counts'][i] for f in folds) for i in range(7)];pair=[sum(f['arms'][name]['pair_counts'][i] for f in folds) for i in range(4)];f,r=v.prior.rates(c);pooled[name]={'counts':c,'pair_counts':pair,'span_f1':f,'token_fpr':r}
 assert sum(f['pairs'] for f in folds)==551 and pooled['P19']['counts'][0]+pooled['P19']['counts'][2]==213 and pooled[h.NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[h.NAMES[1]]['counts'][:3]==[70,99,143]
 diff={n:{'span_f1_delta':pooled['P19']['span_f1']-pooled[n]['span_f1'],'token_fpr_delta':pooled['P19']['token_fpr']-pooled[n]['token_fpr']} for n in h.NAMES}
 result={'scope':'P19 batched local judge TRAIN FULL5 adaptive dev not blind','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'model_revision':REV,'folds':folds,'pooled':pooled,'paired_point_differences':diff};Path('out/p19-full5.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')))

if __name__=='__main__':
 try:
  if sys.argv[1]=='aggregate':aggregate()
  else:fold_run(sys.argv[1],int(sys.argv[2]))
 except Exception as exc:
  print('P19_FAILED_PHASE='+PHASE+' exception='+type(exc).__name__,flush=True);sys.exit(1)
