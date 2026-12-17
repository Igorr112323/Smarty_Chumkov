"""P22 EN full-document chunk fit and own-C-only discrimination gate."""
import json,os,sys,time,traceback
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer,AutoModelForTokenClassification
from huggingface_hub import HfApi
import p21_crosslingual_full5 as p
import p21b_full5 as b
import p14_p15_full5 as h
import v7_ac_collect as v
PHASE='initial'

def chunks(tok,doc):
 raw=tok(doc,add_special_tokens=False,return_offsets_mapping=True);off=raw['offset_mapping'];cuts=[0]+[off[i][0] for i in range(256,len(off),256)]+[len(doc)];out=[doc[cuts[i]:cuts[i+1]] for i in range(len(cuts)-1)];assert ''.join(out)==doc and out;return out

def fit(model,tok,rows):
 model.train();opt=torch.optim.SGD([{'params':model.roberta.parameters(),'lr':1e-5},{'params':model.classifier.parameters(),'lr':.01}]);weight=torch.tensor([1.,3.]);batch=[];windows=updates=chunks_total=0
 def update(batch):
  opt.zero_grad(set_to_none=True);ids=torch.tensor([x[0] for x in batch]);mask=torch.tensor([x[1] for x in batch]);lab=torch.tensor([x[2] for x in batch]);logits=model(input_ids=ids,attention_mask=mask).logits;loss=torch.nn.functional.cross_entropy(logits.reshape(-1,2),lab.reshape(-1),weight=weight,ignore_index=-100);loss.backward();opt.step()
 for i,(_,ans,doc,spans) in enumerate(rows):
  cs=chunks(tok,doc);chunks_total+=len(cs)
  for chunk in cs:
   enc=tok(chunk,ans,truncation='only_second',max_length=512,stride=0,padding='max_length',return_offsets_mapping=True,return_overflowing_tokens=True)
   for j,offsets in enumerate(enc['offset_mapping']):
    seq=enc.sequence_ids(j);labs=[-100 if seq[k]!=1 or end<=start else int(any(start<y and end>x for x,y in spans)) for k,(start,end) in enumerate(offsets)]
    if not any(x!=-100 for x in labs):continue
    batch.append((enc['input_ids'][j],enc['attention_mask'][j],labs));windows+=1
    if len(batch)==2:update(batch);updates+=1;batch=[]
  if (i+1)%16==0:print('P22_TRAIN_DOCS',i+1,'windows',windows,flush=True)
 if batch:update(batch);updates+=1
 model.eval();return {'documents':len(rows),'complete_documents':len(rows),'chunks':chunks_total,'windows':windows,'updates':updates}

def auc(y,s):
 y=np.asarray(y,dtype=int);s=np.asarray(s,dtype=float);pos=int(y.sum());neg=len(y)-pos
 if not pos or not neg:return None
 order=np.argsort(s,kind='mergesort');z=s[order];rank=np.empty(len(s));i=0
 while i<len(s):
  j=i+1
  while j<len(s) and z[j]==z[i]:j+=1
  rank[order[i:j]]=(i+1+j)/2;i=j
 return float((rank[y==1].sum()-pos*(pos+1)/2)/(pos*neg))

def summary(y,s):
 a=auc(y,s);bins={'positive':[0]*20,'negative':[0]*20}
 for label,score in zip(y,s):bins['positive' if label else 'negative'][min(19,int(float(score)*20))]+=1
 return {'auc':a,'positive':sum(y),'negative':len(y)-sum(y),'histogram_005':bins}

def run():
 global PHASE
 assert os.environ.get('GITHUB_ACTIONS')=='true' and os.environ.get('GITHUB_EVENT_NAME')=='workflow_dispatch' and os.environ.get('GITHUB_RUN_ATTEMPT')=='1' and not os.environ.get('SPANVER_ACCEPTANCE')
 torch.set_num_threads(2);torch.manual_seed(20261217);info=HfApi().model_info(p.REPO,revision=p.REV);assert info.sha==p.REV and info.card_data.to_dict().get('license')=='mit'
 PHASE='EN_training_data';rows=p.training_set();tok=AutoTokenizer.from_pretrained(p.REPO,revision=p.REV,use_fast=True);model=AutoModelForTokenClassification.from_pretrained(p.REPO,revision=p.REV,num_labels=2);PHASE='EN_full_chunk_fit';fitinfo=fit(model,tok,rows);del rows
 all_y=[];all_s=[];all_ay=[];all_as=[];folds=[]
 for f,binding in enumerate(v.prior.committed_bindings()[:5]):
  PHASE='C_'+str(f);chain=v.reader.strict_json(v.p4_member(binding,'executed-DAG.json'));c=v.row_order(v.p4_member(binding,'own-C/C-row-order.json'));assert c==chain['C_calibration_ids'] and not set(c)&set(chain['outer_target_ids']);gold=h.subset_gold(c);ys=[];ss=[];ays=[];ass=[]
  for k,pid in enumerate(c):
   row=gold[pid];scores,_=b.predict(model,tok,row)
   for (start,end),score in zip(scores['offsets'],scores['probabilities']):ys.append(int(any(start<=span['end'] and end>span['start'] for span in row['spans'])));ss.append(score)
   ays.append(int(bool(row['spans'])));ass.append(max(scores['probabilities']))
   if (k+1)%25==0:print('P22_C',f,k+1,flush=True)
  folds.append({'fold':f,'pairs':len(c),'token':summary(ys,ss),'answer':summary(ays,ass)});all_y+=ys;all_s+=ss;all_ay+=ays;all_as+=ass
 token=summary(all_y,all_s);answer=summary(all_ay,all_as);assert token['auc'] is not None and answer['auc'] is not None and len(all_ay)==551
 cover=b.coverage;assert cover['C_complete']==cover['C_documents']==551
 passed=token['auc']>=.55 and answer['auc']>=.55
 out={'run_id':int(os.environ['GITHUB_RUN_ID']),'head_sha':os.environ['GITHUB_SHA'],'scope':'P22 own-C only, adaptive TRAIN, no T','fit':fitinfo,'coverage':cover,'folds':folds,'pooled':{'token':token,'answer':answer},'gate_passed':passed};Path('out').mkdir(exist_ok=True);Path('out/p22-gate.json').write_text(json.dumps(out,sort_keys=True,separators=(',',':')))
 if passed:
  PHASE='save_checkpoint';model.save_pretrained('out/p22-model',safe_serialization=True)
 PHASE='complete'
if __name__=='__main__':
 try:run()
 except Exception as e:
  Path('out').mkdir(exist_ok=True);Path('out/p22-phase.json').write_text(json.dumps({'phase':PHASE,'error_type':type(e).__name__}));print('P22_FAILED',PHASE,type(e).__name__,flush=True);sys.exit(1)
