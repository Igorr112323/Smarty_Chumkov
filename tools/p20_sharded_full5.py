"""P20 local 7B chunked verifier; all own-C shards before T shards."""
import json,math,os,re,sys,time
from pathlib import Path
import v7_ac_collect as v
import p11_teacher_full5 as p
import p14_p15_full5 as h
import p18_instruct_full5 as p18
import p19_batched_full5 as p19
PHASE='initial'
SYSTEM='Проверь ответ по этому фрагменту документа. Верни только JSON-массив точных подстрок ответа, не подтверждённых этим фрагментом. Если таких нет, верни []. Никаких пояснений.'

def slices(model,doc,answer):
 def nt(s):return len(model.tokenize(s.encode('utf-8'),add_bos=False))
 prefix='Фрагмент документа: ';suffix='\nОтвет: '+answer
 if nt(SYSTEM)+nt(prefix+suffix)+128>2048:return None
 chunks=[];start=0
 while start<len(doc):
  low,high=start,len(doc)
  while low<high:
   mid=(low+high+1)//2;chunk=doc[start:mid]
   if nt(chunk)<=640 and nt(SYSTEM)+nt(prefix+chunk+suffix)+128<=2048:low=mid
   else:high=mid-1
  if low<=start:return None
  chunks.append(doc[start:low]);start=low
 if not chunks:chunks=['']
 assert ''.join(chunks)==doc
 return chunks

def fallback(text,answer):
 # Extract only valid JSON-quoted strings and retain exact answer matches.
 parts=[]
 for quoted in re.findall(r'"(?:[^"\\]|\\.)*"',text):
  try:s=json.loads(quoted)
  except ValueError:continue
  if type(s)==str and s and s in answer:parts.append(s)
 return p18.parse(json.dumps(parts,ensure_ascii=False),answer)[0]

def infer(model,row):
 answer=row['model_output'];chunks=slices(model,row['document_text'],answer)
 if chunks is None:return [],0,0,1,0
 votes={};retried=0;fallbacks=0
 for chunk in chunks:
  prompt=[{'role':'system','content':SYSTEM},{'role':'user','content':'Фрагмент документа: '+chunk+'\nОтвет: '+answer}]
  result=model.create_chat_completion(messages=prompt,temperature=0,max_tokens=64,seed=0);text=result['choices'][0]['message']['content'];spans,valid=p18.parse(text,answer)
  if not valid:
   retried+=1;again=model.create_chat_completion(messages=[*prompt,{'role':'user','content':'Верни только корректный JSON-массив строк или [].'}],temperature=0,max_tokens=64,seed=0);text=again['choices'][0]['message']['content'];spans,valid=p18.parse(text,answer)
   if not valid:fallbacks+=1;spans=fallback(text,answer)
  for co in set((s['start'],s['end']) for s in spans):votes[co]=votes.get(co,0)+1
 return sorted(votes.items()),len(chunks),retried,0,fallbacks

def predict(votes,n,mode):
 if mode is None or not n:return []
 need={'any':1,'half':(n+1)//2,'all':n}[mode]
 return [{'start':a,'end':b} for (a,b),count in votes if count>=need][:10]

def setup(fold):
 b=v.prior.committed_bindings()[fold];chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));a=chain['A_fit_ids'];c=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));t=chain['outer_target_ids'];assert c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and len(set(a)|set(c)|set(t))==551;return c,t

def part(stage,fold,shard):
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 start=time.monotonic();PHASE='membership';c,t=setup(fold)
 mode=None
 if stage=='T':policy=json.loads(Path('out/p20/policy-'+str(fold)+'.json').read_text());assert policy['fold']==fold;mode=policy['mode']
 ids=(c if stage=='C' else t)[shard::8];PHASE='selected';gold=h.subset_gold(ids);PHASE='model';model=p19.provision();values={}
 for k,pid in enumerate(ids):
  PHASE=stage+'_inference';values[pid]=infer(model,gold[pid]);print('P20_PROGRESS fold='+str(fold)+' shard='+str(shard)+' stage='+stage+' pairs='+str(k+1),flush=True)
 stats={'chunks':sum(x[1] for x in values.values()),'retries':sum(x[2] for x in values.values()),'too_long':sum(x[3] for x in values.values()),'fallbacks':sum(x[4] for x in values.values())};outdir=Path('out/p20');outdir.mkdir(parents=True,exist_ok=True)
 if stage=='C':
  grid=[]
  for mode0 in ('any','half','all',None):
   counts=[0]*7
   for pid in ids:
    x=values[pid];cnt=v.p5_counts(gold[pid],predict(x[0],x[1],mode0));counts=[a+b for a,b in zip(counts,cnt)]
   grid.append(counts)
  result={'fold':fold,'shard':shard,'pairs':len(ids),'grid_counts':grid,'stats':stats};path=outdir/('C-'+str(fold)+'-'+str(shard)+'.json')
 else:
  PHASE='T_controls';controls=v.reader.strict_json(v.p4_member(p.CTRL,'OOF-predictions.json'));pred={i:predict(values[i][0],values[i][1],mode) for i in ids};arms={'P20':h.stats(gold,pred,ids)}
  for name in h.NAMES:arms[name]=h.stats(gold,{i:controls[name][i] for i in ids},ids)
  result={'fold':fold,'shard':shard,'pairs':len(ids),'arms':arms,'stats':stats,'policy':policy,'seconds':round(time.monotonic()-start,2)};path=outdir/('T-'+str(fold)+'-'+str(shard)+'.json')
 path.write_text(json.dumps(result,sort_keys=True,separators=(',',':')));PHASE='complete'

def select():
 folder=Path('out/p20')
 for fold in range(5):
  shards=[json.loads((folder/('C-'+str(fold)+'-'+str(s)+'.json')).read_text()) for s in range(8)];best=None
  for i,mode in enumerate(('any','half','all',None)):
   counts=[sum(x['grid_counts'][i][j] for x in shards) for j in range(7)];f,r=v.prior.rates(counts);key=(f,-r,mode is None,-i)
   if r<=.4 and (best is None or key>best[0]):best=(key,mode,counts,i)
  assert best is not None
  policy={'fold':fold,'mode':best[1],'C_counts':best[2],'grid_index':best[3],'C_pairs':sum(x['pairs'] for x in shards),'C_stats':{k:sum(x['stats'][k] for x in shards) for k in shards[0]['stats']}}
  (folder/('policy-'+str(fold)+'.json')).write_text(json.dumps(policy,sort_keys=True,separators=(',',':')))

def aggregate():
 folder=Path('out/p20');folds=[]
 for fold in range(5):
  shards=[json.loads((folder/('T-'+str(fold)+'-'+str(s)+'.json')).read_text()) for s in range(8)];arms={}
  for name in ('P20',*h.NAMES):
   counts=[sum(x['arms'][name]['counts'][j] for x in shards) for j in range(7)];pair=[sum(x['arms'][name]['pair_counts'][j] for x in shards) for j in range(4)];f,r=v.prior.rates(counts);arms[name]={'counts':counts,'pair_counts':pair,'span_f1':f,'token_fpr':r}
  assert all(x['policy']==shards[0]['policy'] for x in shards)
  folds.append({'fold':fold,'pairs':sum(x['pairs'] for x in shards),'arms':arms,'stats':{k:sum(x['stats'][k] for x in shards) for k in shards[0]['stats']},'policy':shards[0]['policy']})
 pooled={}
 for name in ('P20',*h.NAMES):
  counts=[sum(x['arms'][name]['counts'][j] for x in folds) for j in range(7)];pair=[sum(x['arms'][name]['pair_counts'][j] for x in folds) for j in range(4)];f,r=v.prior.rates(counts);pooled[name]={'counts':counts,'pair_counts':pair,'span_f1':f,'token_fpr':r}
 assert sum(x['pairs'] for x in folds)==551 and pooled['P20']['counts'][0]+pooled['P20']['counts'][2]==213 and pooled[h.NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[h.NAMES[1]]['counts'][:3]==[70,99,143]
 diff={n:{'span_f1_delta':pooled['P20']['span_f1']-pooled[n]['span_f1'],'token_fpr_delta':pooled['P20']['token_fpr']-pooled[n]['token_fpr']} for n in h.NAMES}
 Path('out/p20-full5.json').write_text(json.dumps({'scope':'P20 chunked local verifier TRAIN FULL5 adaptive dev','head_sha':os.environ['GITHUB_SHA'],'run_id':int(os.environ['GITHUB_RUN_ID']),'folds':folds,'pooled':pooled,'paired_point_differences':diff},sort_keys=True,separators=(',',':')))

if __name__=='__main__':
 try:
  if sys.argv[1]=='select':select()
  elif sys.argv[1]=='aggregate':aggregate()
  else:part(sys.argv[1],int(sys.argv[2]),int(sys.argv[3]))
 except Exception as exc:
  print('P20_FAILED_PHASE='+PHASE+' exception='+type(exc).__name__,flush=True);sys.exit(1)
