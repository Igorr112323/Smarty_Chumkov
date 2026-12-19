"""P18 preregistered local quantized verifier; no data or outputs leave CI."""
import hashlib,json,os,sys,time,re
from pathlib import Path
from huggingface_hub import HfApi,hf_hub_download
from llama_cpp import Llama
import v7_ac_collect as v
import p11_teacher_full5 as p
import p14_p15_full5 as h
REPO='Qwen/Qwen2.5-0.5B-Instruct-GGUF';REV='9217f5db79a29953eb74d5343926648285ec7e67';FILE='qwen2.5-0.5b-instruct-q4_k_m.gguf';SHA='74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db';SIZE=491400032
SYSTEM='Ты проверяешь ответ по документу. Верни только JSON-массив точных неподтверждённых подстрок ответа. Если нет ошибок, верни []. Никаких пояснений.'
SAMPLES=[{'role':'user','content':'Документ: Встреча пройдёт в понедельник.\nОтвет: Встреча пройдёт во вторник.'},{'role':'assistant','content':'["во вторник"]'},{'role':'user','content':'Документ: Кошка спит.\nОтвет: Кошка спит.'},{'role':'assistant','content':'[]'}]
PHASE='initial'

def parse(text,answer):
 text=text.strip()
 if text.startswith('```') and text.endswith('```'):
  text=re.sub(r'^```(?:json)?\s*','',text,flags=re.I);text=re.sub(r'\s*```$','',text)
 try:value=json.loads(text)
 except (ValueError,TypeError):return [],False
 if type(value)!=list or not all(type(s)==str for s in value):return [],False
 spans=[];seen=set()
 for part in value:
  if not part:continue
  start=0
  while True:
   i=answer.find(part,start)
   if i<0:break
   key=(i,i+len(part)-1)
   if key not in seen:spans.append({'start':key[0],'end':key[1]});seen.add(key)
   if len(spans)>=10:return spans,True
   start=i+1
 return spans,True

class Model:
 def __init__(self):
  info=HfApi().model_info(REPO,revision=REV);assert info.sha==REV and info.card_data.to_dict().get('license')=='apache-2.0'
  path=Path(hf_hub_download(REPO,FILE,revision=REV));assert path.stat().st_size==SIZE and hashlib.sha256(path.read_bytes()).hexdigest()==SHA
  self.llm=Llama(model_path=str(path),n_ctx=2048,n_threads=2,n_batch=256,verbose=False,seed=0);self.cache={};self.truncated=0;self.answer_too_long=0;self.invalid_json=0
 def predict(self,row):
  pid=row['pair_id']
  if pid in self.cache:return self.cache[pid]
  doc=row['document_text'];answer=row['model_output'];m=self.llm
  def nt(s):return len(m.tokenize(s.encode('utf-8'),add_bos=False))
  fixed=[{'role':'system','content':SYSTEM},*SAMPLES]
  # Bound prompt without approximating characters as tokens; document remains
  # an exact character prefix, answer is never truncated or normalised.
  def tokens(k):return sum(nt(x['content']) for x in fixed)+nt('Документ: '+doc[:k]+'\nОтвет: '+answer)+128
  if tokens(0)>2048:
   self.answer_too_long+=1;self.cache[pid]=[];return []
  lo,hi=0,len(doc)
  while lo<hi:
   mid=(lo+hi+1)//2
   if nt(doc[:mid])<=1280 and tokens(mid)<=2048:lo=mid
   else:hi=mid-1
  if lo<len(doc):self.truncated+=1
  messages=[*fixed,{'role':'user','content':'Документ: '+doc[:lo]+'\nОтвет: '+answer}]
  result=m.create_chat_completion(messages=messages,temperature=0,max_tokens=64,seed=0)
  spans,valid=parse(result['choices'][0]['message']['content'],answer)
  if not valid:self.invalid_json+=1
  self.cache[pid]=spans
  return spans

def select(rows,model):
 best=None;pred={r['pair_id']:model.predict(r) for r in rows}
 for index,limit in enumerate((1,3,5,10,None)):
  counts=[0]*7
  for row in rows:
   spans=[] if limit is None else pred[row['pair_id']][:limit];cnt=v.p5_counts(row,spans);counts=[a+b for a,b in zip(counts,cnt)]
  f,r=v.prior.rates(counts);key=(f,-r,limit is None,-index)
  if r<=.4 and (best is None or key>best[0]):best=(key,limit,counts,index)
 return best[1:]

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 start=time.monotonic();PHASE='model';model=Model();plan=[]
 for b in v.prior.committed_bindings()[:5]:
  chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));a=chain['A_fit_ids'];c=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));t=chain['outer_target_ids'];assert c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and len(set(a)|set(c)|set(t))==551;plan.append((c,t))
 policies=[];choices=[]
 for fold,(c,t) in enumerate(plan):
  PHASE='C_'+str(fold);print('P18_PHASE='+PHASE,flush=True);gold=h.subset_gold(c);limit,counts,index=select([gold[i] for i in c],model);policies.append(limit);choices.append({'fold':fold,'limit':limit,'C_counts':counts,'grid_index':index});del gold
 PHASE='after_all_C';controls=v.reader.strict_json(v.p4_member(p.CTRL,'OOF-predictions.json'));folds=[]
 for fold,((c,t),limit) in enumerate(zip(plan,policies)):
  PHASE='T_'+str(fold);print('P18_PHASE='+PHASE,flush=True);gold=h.subset_gold(t);pred={i:([] if limit is None else model.predict(gold[i])[:limit]) for i in t};arms={'P18':h.stats(gold,pred,t)}
  for name in h.NAMES:arms[name]=h.stats(gold,{i:controls[name][i] for i in t},t)
  folds.append({'fold':fold,'pairs':len(t),'arms':arms});del gold,pred
 pooled={}
 for arm in ('P18',*h.NAMES):
  c=[sum(f['arms'][arm]['counts'][i] for f in folds) for i in range(7)];pair=[sum(f['arms'][arm]['pair_counts'][i] for f in folds) for i in range(4)];f,r=v.prior.rates(c);pooled[arm]={'counts':c,'pair_counts':pair,'span_f1':f,'token_fpr':r}
 assert sum(r['pairs'] for r in folds)==551 and pooled['P18']['counts'][0]+pooled['P18']['counts'][2]==213
 assert pooled[h.NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[h.NAMES[1]]['counts'][:3]==[70,99,143]
 diff={n:{'span_f1_delta':pooled['P18']['span_f1']-pooled[n]['span_f1'],'token_fpr_delta':pooled['P18']['token_fpr']-pooled[n]['token_fpr']} for n in h.NAMES}
 result={'scope':'P18 local Qwen TRAIN FULL5 adaptive dev no VAL/held','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'model_revision':REV,'model_sha256':SHA,'folds':folds,'pooled':pooled,'paired_point_differences':diff,'selected_C_policies':choices,'unique_inferences':len(model.cache),'truncated_documents':model.truncated,'answer_too_long':model.answer_too_long,'invalid_json':model.invalid_json,'elapsed_seconds':round(time.monotonic()-start,2)}
 Path('out').mkdir(exist_ok=True);Path('out/p18-full5.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')));PHASE='complete'

if __name__=='__main__':
 try:run()
 except Exception as exc:
  print('P18_FAILED_PHASE='+PHASE+' exception='+type(exc).__name__,flush=True);sys.exit(1)
