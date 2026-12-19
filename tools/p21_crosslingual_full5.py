"""P21 English RAGTruth-trained multilingual encoder, TRAIN FULL5, no MT."""
import base64,hashlib,json,os,subprocess,sys,time,math
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer,AutoModelForTokenClassification
from huggingface_hub import HfApi
import v7_ac_collect as v
from spanver.v7_token_labels import probability_spans
import p11_teacher_full5 as p
import p14_p15_full5 as h

REPO='FacebookAI/xlm-roberta-base';REV='e73636d4f797dec63c3081bb6ed5c7b0bb3f2089'
RESP='f9ae5913fb9976684f3e13be3cd3465062db54cc';SOURCE='119277774009f110aa58596b93f9512f62594a89'
PHASE='initial'

def blob(sha,size):
 raw=subprocess.check_output(['gh','api','repos/ParticleMedia/RAGTruth/git/blobs/'+sha],stderr=subprocess.DEVNULL);obj=json.loads(raw);value=base64.b64decode(obj['content']);assert obj['sha']==sha and len(value)==size and hashlib.sha1(b'blob '+str(size).encode()+b'\0'+value).hexdigest()==sha
 return value

def training_set():
 info={}
 for line in blob(SOURCE,15117971).splitlines():
  row=json.loads(line);info[str(row['source_id'])]=row.get('source_info')
 rows=[]
 for line in blob(RESP,21458735).splitlines():
  row=json.loads(line)
  if row.get('split')!='train':continue
  if row.get('quality')!='good':continue
  ans=row.get('response');doc=info.get(str(row.get('source_id')));labels=row.get('labels') or []
  if not isinstance(ans,str) or not ans or not doc:continue
  if isinstance(doc,(dict,list)):doc=json.dumps(doc,ensure_ascii=False,sort_keys=True)
  if not isinstance(doc,str):continue
  spans=[];ok=True
  for label in labels:
   a,b=label.get('start'),label.get('end');text=label.get('text')
   if type(a)!=int or type(b)!=int or not 0<=a<b<=len(ans) or (text is not None and text!=ans[a:b]):ok=False;break
   spans.append((a,b))
  if ok:
   key=hashlib.sha256(('p21-20261217:'+str(row['id'])).encode()).hexdigest();rows.append((key,str(row['source_id']),ans,doc,spans))
 rows.sort();selected=[];seen=set();counts=[0,0]
 for key,sid,ans,doc,spans in rows:
  cls=int(bool(spans))
  if counts[cls]>=128 or sid in seen:continue
  selected.append((key,ans,doc,spans));seen.add(sid);counts[cls]+=1
  if counts==[128,128]:break
 assert counts==[128,128] and len(selected)==256
 return selected

def windows(tok,doc,answer):
 ids=tok.encode(doc,add_special_tokens=False);truncated=len(ids)>96
 context=tok.decode(ids[:96],skip_special_tokens=True,clean_up_tokenization_spaces=False)
 encoded=tok(context,answer,truncation='only_second',max_length=256,stride=0,padding='max_length',return_offsets_mapping=True,return_overflowing_tokens=True)
 return encoded,truncated

def fit(model,tok,rows):
 train=[];trunc=0
 for _,ans,doc,spans in rows:
  enc,cut=windows(tok,doc,ans);trunc+=int(cut)
  for i,offsets in enumerate(enc['offset_mapping']):
   seq=enc.sequence_ids(i);lab=[-100 if seq[j]!=1 or b<=a else int(any(a<y and b>x for x,y in spans)) for j,(a,b) in enumerate(offsets)]
   if not any(z!=-100 for z in lab):continue
   train.append((enc['input_ids'][i],enc['attention_mask'][i],lab))
 assert len(train)>=256
 opt=torch.optim.SGD([{'params':model.roberta.parameters(),'lr':1e-5},{'params':model.classifier.parameters(),'lr':.01}]);classweight=torch.tensor([1.,3.]);model.train()
 for start in range(0,len(train),2):
  batch=train[start:start+2];ids=torch.tensor([x[0] for x in batch]);mask=torch.tensor([x[1] for x in batch]);labels=torch.tensor([x[2] for x in batch]);opt.zero_grad(set_to_none=True)
  logits=model(input_ids=ids,attention_mask=mask).logits;loss=torch.nn.functional.cross_entropy(logits.reshape(-1,2),labels.reshape(-1),weight=classweight,ignore_index=-100);loss.backward();opt.step()
 model.eval();return {'examples':len(rows),'positive_examples':128,'negative_examples':128,'windows':len(train),'updates':(len(train)+1)//2,'truncated_english_documents':trunc}

def predict(model,tok,row):
 enc,cut=windows(tok,row['document_text'],row['model_output']);offsets=[];probs=[]
 for i,off in enumerate(enc['offset_mapping']):
  seq=enc.sequence_ids(i);ids=torch.tensor([enc['input_ids'][i]]);mask=torch.tensor([enc['attention_mask'][i]])
  with torch.inference_mode():q=torch.softmax(model(input_ids=ids,attention_mask=mask).logits[0],dim=-1)[:,1].tolist()
  for j,(a,b) in enumerate(off):
   if seq[j]==1 and a<b:offsets.append((a,b));probs.append(float(q[j]))
 assert offsets and all(math.isfinite(x) and 0<=x<=1 for x in probs)
 return {'offsets':offsets,'probabilities':probs},cut

def decode(row,scored,t):
 if t is None:return []
 n=len(scored['offsets']);return probability_spans(row['model_output'],scored['offsets'],[1]*n,[1]*n,scored['probabilities'],threshold=t)

def select(rows,scores):
 best=None
 for idx,t in enumerate([i/20 for i in range(1,20)]+[None]):
  total=[0]*7
  for row in rows:
   counts=v.p5_counts(row,decode(row,scores[row['pair_id']],t));total=[a+b for a,b in zip(total,counts)]
  f,r=v.prior.rates(total);key=(f,-r,t is None,-idx)
  if r<=.4 and (best is None or key>best[0]):best=(key,t,total,idx)
 return best[1:]

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 start=time.monotonic();torch.set_num_threads(2);torch.manual_seed(20261217);info=HfApi().model_info(REPO,revision=REV);assert info.sha==REV and info.card_data.to_dict().get('license')=='mit'
 PHASE='training_data';rows=training_set();PHASE='model';tok=AutoTokenizer.from_pretrained(REPO,revision=REV,use_fast=True);model=AutoModelForTokenClassification.from_pretrained(REPO,revision=REV,num_labels=2);PHASE='fit';fit_report=fit(model,tok,rows);del rows
 plan=[]
 for b in v.prior.committed_bindings()[:5]:
  chain=v.reader.strict_json(v.p4_member(b,'executed-DAG.json'));a=chain['A_fit_ids'];c=v.row_order(v.p4_member(b,'own-C/C-row-order.json'));t=chain['outer_target_ids'];assert c==chain['C_calibration_ids'] and not(set(a)&set(c) or set(a)&set(t) or set(c)&set(t)) and len(set(a)|set(c)|set(t))==551;plan.append((c,t))
 policies=[];choices=[];c_trunc=0
 for fold,(c,t) in enumerate(plan):
  PHASE='C_'+str(fold);print('P21_PHASE='+PHASE,flush=True);gold=h.subset_gold(c);results={i:predict(model,tok,gold[i]) for i in c};c_trunc+=sum(cut for _,cut in results.values());scores={i:x for i,(x,_) in results.items()};threshold,counts,index=select([gold[i] for i in c],scores);policies.append(threshold);choices.append({'fold':fold,'threshold':threshold,'C_counts':counts,'grid_index':index});del gold,results,scores
 PHASE='after_all_C';controls=v.reader.strict_json(v.p4_member(p.CTRL,'OOF-predictions.json'));folds=[];t_trunc=0
 for fold,((c,t),threshold) in enumerate(zip(plan,policies)):
  PHASE='T_'+str(fold);print('P21_PHASE='+PHASE,flush=True);gold=h.subset_gold(t);results={i:predict(model,tok,gold[i]) for i in t};t_trunc+=sum(cut for _,cut in results.values());pred={i:decode(gold[i],results[i][0],threshold) for i in t};arms={'P21':h.stats(gold,pred,t)}
  for name in h.NAMES:arms[name]=h.stats(gold,{i:controls[name][i] for i in t},t)
  folds.append({'fold':fold,'pairs':len(t),'arms':arms});del gold,results,pred
 pooled={}
 for arm in ('P21',*h.NAMES):
  c=[sum(f['arms'][arm]['counts'][i] for f in folds) for i in range(7)];pair=[sum(f['arms'][arm]['pair_counts'][i] for f in folds) for i in range(4)];f,r=v.prior.rates(c);pooled[arm]={'counts':c,'pair_counts':pair,'span_f1':f,'token_fpr':r}
 assert sum(r['pairs'] for r in folds)==551 and pooled['P21']['counts'][0]+pooled['P21']['counts'][2]==213 and pooled[h.NAMES[0]]['counts']==[72,105,141,4431,4211,2965,9229] and pooled[h.NAMES[1]]['counts'][:3]==[70,99,143]
 diff={n:{'span_f1_delta':pooled['P21']['span_f1']-pooled[n]['span_f1'],'token_fpr_delta':pooled['P21']['token_fpr']-pooled[n]['token_fpr']} for n in h.NAMES}
 result={'scope':'P21 English-only transfer TRAIN FULL5 adaptive dev no VAL/held','run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'encoder_revision':REV,'train':fit_report,'folds':folds,'pooled':pooled,'paired_point_differences':diff,'selected_C_policies':choices,'C_truncated_documents':c_trunc,'T_truncated_documents':t_trunc,'elapsed_seconds':round(time.monotonic()-start,2)}
 Path('out').mkdir(exist_ok=True);Path('out/p21-full5.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':')));PHASE='complete'

if __name__=='__main__':
 try:run()
 except Exception as exc:
  Path('out').mkdir(exist_ok=True);Path('out/p21-phase.json').write_text(json.dumps({'phase':PHASE,'failure_type':type(exc).__name__}));print('P21_FAILED_PHASE='+PHASE+' exception='+type(exc).__name__,flush=True);sys.exit(1)
